"""Pydantic inputs/outputs. Password hashes are deliberately not in response models."""
import re
from pydantic import Field, field_validator
from schemas.common import StrictModel


class UserRegister(StrictModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=128, repr=False)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        result = email.strip().lower()
        # Suitable for a classroom exercise; not a full RFC email parser.
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", result):
            raise ValueError("Please enter a valid email")
        return result


class UserPublic(StrictModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool


class TokenResponse(StrictModel):
    access_token: str
    token_type: str = "bearer"
