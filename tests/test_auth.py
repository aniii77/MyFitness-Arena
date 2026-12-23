from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings
from app.models import User
from app.security import create_token, hash_password

GOOD = {
    "name": "Asha Rao",
    "email": "asha@x.com",
    "phone": "+919876543210",
    "age": 25,
    "city": "Bengaluru",
    "password": "Str0ng!pass",
}


def signup(client, **over):
    return client.post("/auth/signup", json={**GOOD, **over})


def add_user(
    db, email="m@x.com", phone="+919811111111", password="Str0ng!pass", role="member"
):
    u = User(
        role=role,
        name="Seed",
        email=email,
        phone=phone,
        password_hash=hash_password(password),
    )
    db.add(u)
    db.flush()
    return u


# ---------- signup ----------
def test_signup_success(client, db):
    r = signup(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "asha@x.com" and body["role"] == "member"
    assert "password" not in body and "password_hash" not in body
    assert client.cookies.get("access_token") and client.cookies.get("csrf_token")
    stored = db.query(User).filter_by(email="asha@x.com").one()
    assert stored.password_hash.startswith("$argon2id$")


def test_signup_normalizes_email_and_phone(client):
    r = signup(client, email="ASHA@X.com", phone="98765 43210")
    assert r.status_code == 201
    assert r.json()["email"] == "asha@x.com" and r.json()["phone"] == "+919876543210"


def test_signup_cannot_choose_role(client):
    r = signup(client, role="admin")
    assert r.status_code == 201 and r.json()["role"] == "member"


def test_duplicate_email_case_insensitive(client):
    assert signup(client).status_code == 201
    assert signup(client, email="ASHA@x.com", phone="+919822222222").status_code == 409


def test_duplicate_phone_different_format(client):
    assert signup(client).status_code == 201
    assert signup(client, email="b@x.com", phone="9876543210").status_code == 409


def test_missing_fields_422(client):
    for field in ["name", "email", "phone", "age", "city", "password"]:
        data = {k: v for k, v in GOOD.items() if k != field}
        assert client.post("/auth/signup", json=data).status_code == 422, field


def test_bad_values_422(client):
    assert signup(client, age=5).status_code == 422
    assert signup(client, age=200).status_code == 422
    assert signup(client, age="abc").status_code == 422
    assert signup(client, password="short").status_code == 422
    assert signup(client, phone="12345").status_code == 422
    assert signup(client, email="not-an-email").status_code == 422


# ---------- login ----------
def test_login_by_email_and_phone(client, db):
    add_user(db)
    assert (
        client.post(
            "/auth/login", json={"identifier": "m@x.com", "password": "Str0ng!pass"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/auth/login", json={"identifier": "M@X.com", "password": "Str0ng!pass"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/auth/login", json={"identifier": "98111 11111", "password": "Str0ng!pass"}
        ).status_code
        == 200
    )


def test_login_failures_look_identical(client, db):
    add_user(db)
    wrong = client.post(
        "/auth/login", json={"identifier": "m@x.com", "password": "nope-nope"}
    )
    unknown = client.post(
        "/auth/login", json={"identifier": "ghost@x.com", "password": "nope-nope"}
    )
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_soft_deleted_user_cannot_login(client, db):
    u = add_user(db)
    u.deleted_at = datetime.now(timezone.utc)
    db.flush()
    r = client.post(
        "/auth/login", json={"identifier": "m@x.com", "password": "Str0ng!pass"}
    )
    assert r.status_code == 401


# ---------- /me and sessions ----------
def test_me_requires_login(client):
    assert client.get("/auth/me").status_code == 401


def test_me_after_login(client):
    signup(client)
    r = client.get("/auth/me")
    assert r.status_code == 200 and r.json()["email"] == "asha@x.com"


def test_tampered_token_rejected(client):
    signup(client)
    # Python's cookie jar stores host-only cookies for the single-label
    # TestClient host as "testserver.local". set() must use that domain
    # or the original session cookie is what /auth/me receives.
    client.cookies.set(
        "access_token",
        client.cookies.get("access_token") + "x",
        domain="testserver.local",
    )
    assert client.get("/auth/me").status_code == 401


def test_expired_token_rejected(client):
    r = signup(client)
    uid = r.json()["id"]
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    expired = jwt.encode(
        {"sub": str(uid), "exp": past}, settings.secret_key, algorithm="HS256"
    )
    client.cookies.set("access_token", expired, domain="testserver.local")
    assert client.get("/auth/me").status_code == 401


def test_deleted_user_with_valid_token_rejected(client, db):
    r = signup(client)
    db.query(User).filter_by(id=r.json()["id"]).update(
        {"deleted_at": datetime.now(timezone.utc)}
    )
    db.flush()
    assert client.get("/auth/me").status_code == 401


def test_admin_session_is_shorter():
    def lifetime(role):
        token, _ = create_token(1, role)
        d = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return d["exp"] - d["iat"]

    assert lifetime("admin") < lifetime("member")


# ---------- logout and CSRF ----------
def test_logout_needs_csrf_header(client):
    signup(client)
    assert client.post("/auth/logout").status_code == 403
    assert (
        client.post("/auth/logout", headers={"X-CSRF-Token": "wrong"}).status_code
        == 403
    )


def test_logout_clears_session(client):
    signup(client)
    token = client.cookies.get("csrf_token")
    assert (
        client.post("/auth/logout", headers={"X-CSRF-Token": token}).status_code == 200
    )
    assert client.get("/auth/me").status_code == 401


# ---------- rate limiting ----------
def test_login_rate_limited(client):
    from app.limiter import limiter

    limiter.enabled = True
    limiter.reset()
    codes = [
        client.post(
            "/auth/login", json={"identifier": "g@x.com", "password": "whatever1"}
        ).status_code
        for _ in range(7)
    ]
    assert codes[:5] == [401] * 5
    assert 429 in codes[5:]
