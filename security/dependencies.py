"""Reusable FastAPI dependencies for authentication and authorization."""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import models
from database.session import get_db
from security.tokens import verify_access_token

bearer_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_current_user(
    token: str = Depends(bearer_scheme), db: Session = Depends(get_db)
) -> models.User:
    user_id = verify_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.get(models.User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User is unavailable",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(user: models.User = Depends(get_current_user)) -> models.User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator role required")
    return user


def check_scenario_access(db: Session, scenario_id: int, user: models.User):
    row = db.get(models.Scenario, scenario_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Scenario not found")
    if user.role != "admin" and row.owner_id != user.id:
        raise HTTPException(status_code=403, detail="You do not own this scenario")
    return row
