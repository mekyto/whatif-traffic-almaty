"""Create an ADMIN account. Admin rights are NEVER granted through /auth/register.

Two ways:
1) Local, interactive:   python -m scripts.create_admin
2) On hosting (Render):  python -m scripts.create_admin --from-env
   reads ADMIN_USERNAME, ADMIN_EMAIL, ADMIN_PASSWORD from environment variables.
   If the variables are empty or the admin already exists, it does nothing.
"""
import os
import sys
from getpass import getpass

from pydantic import ValidationError
from sqlalchemy import func, select

from database import models
from database.session import get_session_factory
from schemas.auth import UserRegister
from services.auth_service import create_user


def from_env():
    username = os.getenv("ADMIN_USERNAME", "").strip()
    email = os.getenv("ADMIN_EMAIL", "").strip()
    password = os.getenv("ADMIN_PASSWORD", "")
    if not (username and email and password):
        print("ADMIN_* variables not set, skipping admin creation.")
        return
    with get_session_factory()() as db:
        exists = db.scalar(select(models.User.id).where(func.lower(models.User.username) == username.lower()))
        if exists is not None:
            print(f"Admin '{username}' already exists.")
            return
        try:
            data = UserRegister(username=username, email=email, password=password)
        except ValidationError as error:
            # Never print error itself: pydantic would include the password value in the logs.
            fields = ", ".join(str(e["loc"][0]) for e in error.errors())
            print(f"Admin NOT created: invalid {fields} (password needs 10+ characters). Server starts anyway.")
            return
        create_user(db, data, role="admin")
    print(f"Administrator '{username}' created from environment variables.")


def interactive():
    print("Create a WhatIf Traffic ADMIN account (local terminal only)")
    username = input("Username: ").strip()
    email = input("Email: ").strip()
    password = getpass("Password (10+ characters): ")
    confirm = getpass("Confirm password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match. No account created.")
    data = UserRegister(username=username, email=email, password=password)
    with get_session_factory()() as db:
        created = create_user(db, data, role="admin")
    print(f"Administrator '{created.username}' created. Password was not printed or stored as plaintext.")


if __name__ == "__main__":
    from_env() if "--from-env" in sys.argv else interactive()
