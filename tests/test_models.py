import pytest
from sqlalchemy.exc import IntegrityError
from tests.conftest import make_user

def test_single_admin_enforced(db):
    db.add(make_user(role="admin", email="admin@x.com", phone="+919000000001"))
    db.flush()
    db.add(make_user(role="admin", email="admin2@x.com", phone="+919000000002"))
    with pytest.raises(IntegrityError, match="uq_single_admin"):
        db.flush()

def test_many_members_allowed(db):
    db.add(make_user(email="m1@x.com", phone="+919000000011"))
    db.add(make_user(email="m2@x.com", phone="+919000000012"))
    db.flush()

def test_duplicate_email_rejected(db):
    db.add(make_user(email="a@x.com", phone="+919000000021"))
    db.flush()
    db.add(make_user(email="a@x.com", phone="+919000000022"))
    with pytest.raises(IntegrityError):
        db.flush()

def test_duplicate_phone_rejected(db):
    db.add(make_user(email="a@x.com", phone="+919000000031"))
    db.flush()
    db.add(make_user(email="b@x.com", phone="+919000000031"))
    with pytest.raises(IntegrityError):
        db.flush()

def test_uppercase_email_rejected(db):
    db.add(make_user(email="A@X.com"))
    with pytest.raises(IntegrityError, match="ck_users_email_lower"):
        db.flush()

def test_non_e164_phone_rejected(db):
    db.add(make_user(phone="9876543210"))
    with pytest.raises(IntegrityError, match="ck_users_phone_e164"):
        db.flush()

def test_bad_role_rejected(db):
    db.add(make_user(role="superuser"))
    with pytest.raises(IntegrityError, match="ck_users_role"):
        db.flush()

def test_age_out_of_range_rejected(db):
    db.add(make_user(age=5))
    with pytest.raises(IntegrityError, match="ck_users_age"):
        db.flush()

def test_missing_email_rejected(db):
    u = make_user(); u.email = None
    db.add(u)
    with pytest.raises(IntegrityError):
        db.flush()