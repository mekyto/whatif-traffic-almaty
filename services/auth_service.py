"""Registration and login business rules."""
from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from database import models
from database.utils import commit
from schemas.auth import UserPublic, UserRegister
from security.passwords import hash_password, verify_password


def _public(user: models.User) -> UserPublic:
    return UserPublic.model_validate(user, from_attributes=True)


def create_user(db: Session, data: UserRegister, *, role: str = "user") -> UserPublic:
    if role not in ("user", "admin"):
        raise ValueError("Unsupported role")
    # Self-registration never accepts or sets admin; only the local CLI uses role='admin'.
    exists = db.scalar(select(models.User.id).where(or_(
        func.lower(models.User.username) == data.username.lower(),
        func.lower(models.User.email) == data.email.lower(),
    )))
    if exists is not None:
        raise HTTPException(status_code=409, detail="Username or email is already registered")
    user = models.User(
        username=data.username, email=data.email,
        password_hash=hash_password(data.password), role=role,
        is_active=True,
    )
    db.add(user)
    commit(db)
    return _public(user)


def authenticate(db: Session, identifier: str, password: str) -> models.User | None:
    clean = identifier.strip().lower()
    user = db.scalar(select(models.User).where(or_(
        func.lower(models.User.username) == clean,
        func.lower(models.User.email) == clean,
    )))
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user
