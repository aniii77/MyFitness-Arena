from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import settings

_ph = PasswordHasher()
# Verified against when the user doesn't exist, so timing doesn't reveal which accounts exist.
DUMMY_HASH = _ph.hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def create_token(user_id: int, role: str) -> tuple[str, int]:
    """Returns (token, lifetime_seconds)."""
    hours = (
        settings.admin_session_hours
        if role == "admin"
        else settings.member_session_hours
    )
    now = datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(hours=hours)}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256"), hours * 3600


def decode_token(token: str) -> int | None:
    try:
        data = jwt.decode(
            token,
            settings.secret_key,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
        return int(data["sub"])
    except (jwt.PyJWTError, ValueError):
        return None
