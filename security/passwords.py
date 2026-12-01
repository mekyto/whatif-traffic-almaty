"""Secure password hashing with Argon2id, not plaintext and not reversible encryption."""
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError, VerificationError

_hasher = PasswordHasher()  # defaults to Argon2id with randomized salt


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, saved_hash: str) -> bool:
    try:
        return _hasher.verify(saved_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, ValueError):
        return False
