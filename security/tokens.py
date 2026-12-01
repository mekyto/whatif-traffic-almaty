"""Signed, expiring JWTs; the role is loaded from the DB, not trusted from the token."""
import os
from datetime import datetime, timedelta, timezone
import jwt

ISSUER = "whatif-traffic"
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30


def _secret() -> str:
    key = os.getenv("JWT_SECRET_KEY", "")
    if len(key) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY is missing or too short (at least 32 characters). "
            "Run ./start_postgres_app.sh or set the key in .env."
        )
    return key


def create_access_token(user_id: int, expires_minutes: int = ACCESS_TOKEN_MINUTES) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id), "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
        "iss": ISSUER, "type": "access",
    }
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def verify_access_token(token: str) -> int | None:
    try:
        claims = jwt.decode(
            token, _secret(), algorithms=[ALGORITHM],
            issuer=ISSUER, options={"require": ["exp", "sub", "iat", "iss"]},
        )
        if claims.get("type") != "access":
            return None
        subject = claims["sub"]
        if not isinstance(subject, str) or not subject.isdecimal():
            return None
        return int(subject)
    except jwt.PyJWTError:
        return None
