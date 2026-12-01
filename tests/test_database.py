"""Assignment 6: persistence, relationships, migration and integrity tests."""
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from database import models
from database.base import Base
from scripts.seed import seed


def test_intersection_one_to_many_and_conflicting_deletion(client):
    node = client.get("/intersections/B")
    assert node.status_code == 200
    assert node.json()["name"]
    assert set([1, 2, 4]).issubset(set(node.json()["connected_road_ids"]))
    assert client.post("/scenarios", json={
        "name": "Close B to E", "scenario_type": "closure", "road_id": 4
    }).status_code == 201
    assert client.post("/scenarios", json={
        "name": "Bus lane B to E", "scenario_type": "bus_lane", "road_id": 4
    }).status_code == 201
    assert len([s for s in client.get("/scenarios").json() if s["road_id"] == 4]) == 2
    assert client.delete("/roads/4").status_code == 409
    assert client.delete("/intersections/B").status_code == 409


def test_intersection_create_and_fk_reference(client):
    assert client.post("/intersections", json={"code": "J", "name": "Новый учебный перекрёсток"}).status_code == 201
    assert client.post("/intersections", json={"code": "J", "name": "Опять"}).status_code == 409
    assert client.post("/roads", json={
        "name": "Новый участок", "source": "A", "target": "J", "length_km": 0.6,
        "speed_kmh": 40, "lanes": 2, "capacity": 800, "green_ratio": 0.6
    }).status_code == 201
    assert client.delete("/intersections/J").status_code == 409
    assert client.delete("/roads/13").status_code == 204
    assert client.delete("/intersections/J").status_code == 204
    assert client.post("/roads", json={
        "name": "Missing foreign key", "source": "A", "target": "J", "length_km": .6,
        "speed_kmh": 40, "lanes": 2, "capacity": 800, "green_ratio": .6
    }).status_code == 400


def test_records_survive_new_database_engine_and_seed_is_idempotent(client, db_setup):
    _, factory, _ = db_setup
    created = client.post("/scenarios", json={
        "name": "Persist after restart", "scenario_type": "closure", "road_id": 4
    })
    assert created.status_code == 201
    db_url = factory.kw["bind"].url
    # An independent engine and session reads the same disk-backed database.
    second_engine = create_engine(db_url)
    try:
        with sessionmaker(second_engine)() as another_session:
            assert another_session.scalar(select(models.Scenario.name).where(
                models.Scenario.id == created.json()["id"]
            )) == "Persist after restart"
            seed(another_session)
            assert len(another_session.scalars(select(models.Road.id)).all()) == 12
        assert len(client.get("/scenarios").json()) == 1
    finally:
        second_engine.dispose()


def test_database_fk_constraint_directly(db_setup):
    _, factory, _ = db_setup
    with factory() as db:
        db.add(models.Scenario(name="Bad relationship", scenario_type="closure", road_id=999))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()
        db.add(models.Road(name="Invalid lanes", source="A", target="B", length_km=1,
                           speed_kmh=40, lanes=0, capacity=800, green_ratio=.6))
        with pytest.raises(IntegrityError):
            db.commit()
        db.rollback()


def test_alembic_migration_creates_schema_on_empty_database(tmp_path, monkeypatch):
    empty_db = tmp_path / "migration_test.sqlite"
    url = f"sqlite:///{empty_db}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    engine = create_engine(url)
    with engine.connect() as db:
        tables = set(inspect(db).get_table_names())
        assert {"alembic_version", "intersections", "roads", "demands", "scenarios", "users"} <= tables
        assert db.scalar(text("SELECT version_num FROM alembic_version")) == "0002_auth"
        fk = inspect(db).get_foreign_keys("scenarios")
        assert any("road_id" in item["constrained_columns"] for item in fk)
    engine.dispose()
    command.downgrade(config, "base")
    engine = create_engine(url)
    try:
        assert "roads" not in inspect(engine).get_table_names()
    finally:
        engine.dispose()
