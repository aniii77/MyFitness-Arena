import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.config import settings
from app.models import Base, User

@pytest.fixture(scope="session")
def engine():
    if not settings.test_database_url.rstrip("/").endswith("_test"):
        raise RuntimeError("TEST_DATABASE_URL must point to a database whose name ends with _test")
    e = create_engine(settings.test_database_url)
    Base.metadata.drop_all(e)
    Base.metadata.create_all(e)
    yield e
    e.dispose()

@pytest.fixture
def db(engine):
    conn = engine.connect()
    trans = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    trans.rollback()      # every test leaves the DB clean
    conn.close()

def make_user(role="member", email="a@x.com", phone="+919876543210", **kw):
    return User(role=role, name="Test", email=email, phone=phone,
                password_hash="x", **kw)