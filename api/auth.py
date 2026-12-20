"""HTTP login and composable authentication/authorization dependencies."""
from typing import Annotated
import logging
from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import get_db
from models import User
from schemas import RegistrationIn, Token, UserOut
from security import DUMMY_HASH, create_access_token, password_hash, read_access_token
import services

SessionDep = Annotated[Session, Depends(get_db)]
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)
router = APIRouter(prefix="/auth", tags=["auth"])
login_limiter = services.SlidingWindowLimiter(5, 15 * 60)
logger = logging.getLogger(__name__)


@router.post("/register", status_code=201, response_model=UserOut)
def register(data: RegistrationIn, db: SessionDep):
    return services.register(db, data.name, str(data.email).lower(),
                             password_hash.hash(data.password))


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email))
    hashed = user.password_hash if user else DUMMY_HASH
    valid = password_hash.verify(password, hashed)
    return user if user and valid else None


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: SessionDep):
    email = form.username.strip().lower()
    # Reserve a slot before the expensive hash check to prevent concurrent bypass.
    retry = login_limiter.reserve(email)
    if retry is not None:
        logger.warning("%s Login rate limit for %r", datetime.now(timezone.utc).isoformat(), email[:320])
        raise HTTPException(429, "Too many failed attempts", headers={"Retry-After": str(retry)})
    user = authenticate(db, email, form.password)
    if user is None:
        logger.warning("%s Login failed for %r", datetime.now(timezone.utc).isoformat(), email[:320])
        raise unauthorized("Incorrect email or password")
    login_limiter.clear(email)
    return Token(access_token=create_access_token(user.id))


def get_optional_user(
    request: Request, token: Annotated[str | None, Depends(oauth2_scheme)], db: SessionDep,
) -> User | None:
    if token is None:
        return None
    try:
        user_id = read_access_token(token)
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid or expired token") from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized("Invalid or expired token")
    request.state.audit_user_id = user.id
    return user


def get_current_user(user: Annotated[User | None, Depends(get_optional_user)]) -> User:
    if user is None:
        raise unauthorized("Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin role required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def can_access_student(user: User, student_id: int) -> bool:
    return user.role == "admin" or user.student_id == student_id
