"""Assignment 7: registration/login, secure hashes, JWT and owner/role permissions."""
from sqlalchemy import select
from database import models
from security.tokens import create_access_token


def register(anon, name="alice", email=None, password="Pass12345678"):
    return anon.post("/auth/register", json={
        "username": name, "email": email or f"{name}@example.com", "password": password
    })


def login(anon, name="alice", password="Pass12345678"):
    return anon.post("/auth/login", data={"username": name, "password": password})


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_registration_login_and_me_no_plaintext(anon, db_setup):
    r = register(anon)
    assert r.status_code == 201, r.text
    assert r.json()["role"] == "user"
    assert "password" not in r.json()
    assert "password_hash" not in r.json()
    _, factory, _ = db_setup
    with factory() as db:
        saved = db.scalar(select(models.User).where(models.User.username == "alice"))
        assert saved is not None
        assert saved.password_hash.startswith("$argon2id$")
        assert "Pass12345678" not in saved.password_hash
    token = login(anon).json()["access_token"]
    r = anon.get("/auth/me", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["username"] == "alice"
    assert r.json()["role"] == "user"
    assert "password_hash" not in r.json()
    assert anon.get("/roads", headers=auth(token)).status_code == 200


def test_duplicate_register_case_insensitive_and_no_admin_privilege(anon):
    assert register(anon).status_code == 201
    assert register(anon, "ALICE", "another@example.com").status_code == 409
    assert register(anon, "another", "ALICE@EXAMPLE.COM").status_code == 409
    assert anon.post("/auth/register", json={"username": "hack", "email": "hack@example.org", "password": "SomePassword99", "role": "admin"}).status_code == 422
    assert register(anon, "ab").status_code == 422
    assert register(anon, "charlie", password="short").status_code == 422
    assert register(anon, "charlie", email="not-email").status_code == 422


def test_login_rejects_invalid_credentials_and_has_form_oauth2(anon):
    assert register(anon).status_code == 201
    assert login(anon, password="wrongpassword").status_code == 401
    assert login(anon, name="nobody").status_code == 401
    assert login(anon, name="ALICE@EXAMPLE.COM").status_code == 200
    assert "Bearer" in anon.post("/auth/login", data={"username": "alice", "password": "nope"}).headers["www-authenticate"]
    docs = anon.get("/openapi.json").json()
    scheme = docs["components"]["securitySchemes"]["OAuth2PasswordBearer"]
    assert scheme["flows"]["password"]["tokenUrl"] == "auth/login"


def test_protected_endpoints_require_valid_token(anon):
    for endpoint in ["/roads", "/demands", "/scenarios", "/analysis/baseline", "/traffic/live", "/intersections", "/auth/me"]:
        assert anon.get(endpoint).status_code == 401, endpoint
        assert anon.get(endpoint, headers=auth("garbage")).status_code == 401, endpoint
    assert anon.get("/health").status_code == 200
    assert anon.get("/docs").status_code == 200


def test_expired_and_tampered_token_rejected(anon, monkeypatch):
    assert register(anon).status_code == 201
    token = login(anon).json()["access_token"]
    assert anon.get("/auth/me", headers=auth(token + "changed")).status_code == 401
    expired = create_access_token(2, expires_minutes=-1)
    assert anon.get("/auth/me", headers=auth(expired)).status_code == 401
    assert anon.get("/auth/me", headers=auth("nonsense")).status_code == 401


def test_user_permissions_and_ownership(anon, client):
    assert register(anon, "alice").status_code == 201
    assert register(anon, "bob").status_code == 201
    alice = auth(login(anon, "alice").json()["access_token"])
    bob = auth(login(anon, "bob").json()["access_token"])
    # Ordinary users can read roads but not change system-wide data.
    assert anon.get("/roads", headers=alice).status_code == 200
    assert anon.post("/roads", json={"name": "New road"}, headers=alice).status_code == 403
    assert anon.patch("/roads/4", json={"lanes":1}, headers=alice).status_code == 403
    assert anon.delete("/roads/4", headers=alice).status_code == 403
    assert anon.post("/demands", json={"origin":"A","destination":"C","vehicles":15}, headers=alice).status_code == 403
    assert anon.post("/intersections", json={"code":"Z","name":"Private test"}, headers=alice).status_code == 403
    item = anon.post("/scenarios", headers=alice,
        json={"name":"Alice closes road", "scenario_type":"closure", "road_id":4})
    assert item.status_code == 201, item.text
    sid = item.json()["id"]
    assert item.json()["owner_id"] == anon.get("/auth/me", headers=alice).json()["id"]
    assert len(anon.get("/scenarios", headers=alice).json()) == 1
    assert anon.get("/scenarios", headers=bob).json() == []
    assert anon.get(f"/scenarios/{sid}", headers=bob).status_code == 403
    assert anon.patch(f"/scenarios/{sid}", json={"name":"Stolen"}, headers=bob).status_code == 403
    assert anon.delete(f"/scenarios/{sid}", headers=bob).status_code == 403
    assert anon.get(f"/scenarios/{sid}/analysis", headers=bob).status_code == 403
    assert anon.get(f"/analysis/compare?scenario_ids={sid}", headers=bob).status_code == 403
    assert anon.get(f"/analysis/compare?scenario_ids={sid}", headers=alice).status_code == 200
    assert client.get(f"/scenarios/{sid}").status_code == 200  # admin
    assert client.patch(f"/scenarios/{sid}", json={"name":"Admin renamed"}).status_code == 200
    assert anon.delete(f"/scenarios/{sid}", headers=alice).status_code == 204


def test_legacy_v2_scenarios_only_admin(anon, client, db_setup):
    _, factory, _ = db_setup
    with factory() as db:
        legacy = models.Scenario(name="V2 old scenario", scenario_type="closure", road_id=4, owner_id=None)
        db.add(legacy); db.commit(); legacy_id=legacy.id
    assert register(anon).status_code == 201
    token = login(anon).json()["access_token"]
    assert anon.get("/scenarios", headers=auth(token)).json() == []
    assert anon.get(f"/scenarios/{legacy_id}", headers=auth(token)).status_code == 403
    assert any(v["id"] == legacy_id for v in client.get("/scenarios").json())


def test_disabled_user_jwt_does_not_bypass_db(anon, db_setup):
    assert register(anon).status_code == 201
    token = login(anon).json()["access_token"]
    _, factory, _ = db_setup
    with factory() as db:
        row = db.scalar(select(models.User).where(models.User.username == "alice"))
        row.is_active = False
        db.commit()
    assert anon.get("/auth/me", headers=auth(token)).status_code == 401


def test_admin_can_change_roads_and_preexisting_traffic_still_works(client):
    assert client.patch("/roads/4", json={"speed_kmh":42}).status_code == 200
    assert client.get("/analysis/baseline").status_code == 200
    created = client.post("/scenarios", json={"name":"Admin bus lane", "scenario_type":"bus_lane", "road_id":4})
    assert created.status_code == 201
    assert client.get(f"/scenarios/{created.json()['id']}/analysis").status_code == 200
    assert client.get("/traffic/live").status_code == 200


def test_upgrade_v2_database_preserves_old_scenarios(tmp_path, monkeypatch):
    """Crucial: a real existing V2 schema with data survives migration to V3."""
    from pathlib import Path
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine, text, inspect

    url = f"sqlite:///{tmp_path / 'v2_to_v3.sqlite3'}"
    monkeypatch.setenv("DATABASE_URL", url)
    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(cfg, "0001_initial")
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO intersections (code, name) VALUES ('B','Node B'),('E','Node E')"))
        conn.execute(text("""
            INSERT INTO roads (id,name,source,target,length_km,speed_kmh,lanes,capacity,green_ratio)
            VALUES (4,'Old V2 road','B','E',0.9,40,2,1000,0.6)
        """))
        conn.execute(text("""
            INSERT INTO scenarios (id,name,scenario_type,road_id,green_ratio)
            VALUES (15,'Old V2 closure','closure',4,NULL)
        """))
    engine.dispose()
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    with engine.connect() as conn:
        saved = conn.execute(text("SELECT id,name,road_id,owner_id FROM scenarios WHERE id=15")).one()
        assert saved == (15, "Old V2 closure", 4, None)
        assert "users" in inspect(conn).get_table_names()
        assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "0002_auth"
    engine.dispose()
