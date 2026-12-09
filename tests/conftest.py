"""Tests use isolated file-based SQLite, with foreign keys on, not a fake dictionary store.
The production application always requires DATABASE_URL (PostgreSQL).
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from database.base import Base
from database import models  # noqa: F401
from database.session import get_db
from security.passwords import hash_password
from security.tokens import create_access_token
from main import app
from scripts.seed import seed


@pytest.fixture
def db_setup(tmp_path, monkeypatch):
    monkeypatch.setenv("DGIS_API_KEY", "")
    monkeypatch.setenv("JWT_SECRET_KEY", "TEST_ONLY_SECRET_DO_NOT_USE_IN_REAL_PROJECT_" + "x" * 40)
    url = f"sqlite:///{tmp_path / 'tests.sqlite3'}"
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def enable_fk(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    with factory() as db:
        seed(db)
        from database.models import User
        admin = User(username="testadmin", email="testadmin@example.org", role="admin",
                     password_hash=hash_password("AdminPassExample2026"), is_active=True)
        db.add(admin)
        db.commit()
        admin_id = admin.id

    def override_get_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield engine, factory, admin_id
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.fixture
def client(db_setup):
    with TestClient(app) as client:
        client.headers.update({"Authorization": "Bearer " + create_access_token(db_setup[2])})
        yield client


@pytest.fixture
def anon(db_setup):
    with TestClient(app) as client:
        yield client
