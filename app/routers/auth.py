import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.deps import COOKIE_NAME, CSRF_COOKIE, csrf_protect, get_current_user
from app.limiter import limiter
from app.models import User
from app.schemas.auth import LoginIn, SignupIn, UserOut
from app.security import DUMMY_HASH, create_token, hash_password, verify_password
from app.services.identity import normalize_phone

router = APIRouter(prefix="/auth", tags=["auth"])


def set_auth_cookies(response: Response, user: User) -> None:
    token, max_age = create_token(user.id, user.role)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )
    # Readable by the frontend JS on purpose: it echoes this value in the X-CSRF-Token header.
    response.set_cookie(
        CSRF_COOKIE,
        secrets.token_urlsafe(32),
        max_age=max_age,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


@router.post("/signup", status_code=201, response_model=UserOut)
@limiter.limit("10/hour")
def signup(
    request: Request, response: Response, body: SignupIn, db: Session = Depends(get_db)
):
    user = User(
        role="member",
        name=body.name,
        email=body.email,
        phone=body.phone,
        password_hash=hash_password(body.password),
        age=body.age,
        city=body.city,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email or phone already exists")
    db.refresh(user)
    set_auth_cookies(response, user)
    return user


def _find_user(db: Session, identifier: str) -> User | None:
    if "@" in identifier:
        cond = User.email == identifier.lower()
    else:
        try:
            cond = User.phone == normalize_phone(identifier)
        except ValueError:
            return None
    return db.scalar(select(User).where(cond, User.deleted_at.is_(None)))


@router.post("/login", response_model=UserOut)
@limiter.limit("5/minute")
def login(
    request: Request, response: Response, body: LoginIn, db: Session = Depends(get_db)
):
    user = _find_user(db, body.identifier)
    ok = verify_password(user.password_hash if user else DUMMY_HASH, body.password)
    if user is None or not ok:
        raise HTTPException(401, "Invalid credentials")
    set_auth_cookies(response, user)
    return user


@router.post("/logout", dependencies=[Depends(csrf_protect)])
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"detail": "Logged out"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
