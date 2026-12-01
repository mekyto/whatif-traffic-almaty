from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import models
from database.utils import commit
from schemas.scenario import Scenario, ScenarioCreate, ScenarioUpdate
from services.helpers import checked_patch, error


def _schema(row: models.Scenario) -> Scenario:
    return Scenario.model_validate(row, from_attributes=True)


def _check_scenario(db: Session, data: ScenarioCreate | Scenario):
    road = db.get(models.Road, data.road_id)
    if road is None:
        error(404, "Road not found")
    if data.scenario_type == "bus_lane" and road.lanes < 2:
        error(409, "Bus lane requires a road with at least two lanes")
    if data.scenario_type == "traffic_light" and data.green_ratio == road.green_ratio:
        error(409, "New green_ratio must differ from the current signal setting")


def _check_name(db: Session, name: str, exclude_id: int | None = None):
    stmt = select(models.Scenario.id).where(func.lower(models.Scenario.name) == name.lower())
    for found_id in db.scalars(stmt):
        if found_id != exclude_id:
            error(409, "A scenario with this name already exists")


def list_scenarios(db: Session, scenario_type: str | None = None, user: models.User | None = None):
    stmt = select(models.Scenario).order_by(models.Scenario.id)
    if scenario_type:
        stmt = stmt.where(models.Scenario.scenario_type == scenario_type)
    if user is not None and user.role != "admin":
        stmt = stmt.where(models.Scenario.owner_id == user.id)
    return [_schema(s) for s in db.scalars(stmt)]


def get_scenario(db: Session, scenario_id: int):
    row = db.get(models.Scenario, scenario_id)
    if row is None:
        error(404, "Scenario not found")
    return _schema(row)


def create_scenario(db: Session, data: ScenarioCreate, owner_id: int | None = None):
    _check_scenario(db, data)
    _check_name(db, data.name)
    row = models.Scenario(**data.model_dump(), owner_id=owner_id)
    db.add(row)
    commit(db)
    return _schema(row)


def update_scenario(db: Session, scenario_id: int, patch: ScenarioUpdate):
    changes = checked_patch(patch)
    row = db.get(models.Scenario, scenario_id)
    if row is None:
        error(404, "Scenario not found")
    if "green_ratio" in changes and row.scenario_type != "traffic_light":
        error(400, "Only traffic_light scenarios can change green_ratio")
    candidate = Scenario(**{**_schema(row).model_dump(), **changes})
    _check_scenario(db, candidate)
    _check_name(db, candidate.name, exclude_id=scenario_id)
    for field, value in changes.items():
        setattr(row, field, value)
    commit(db)
    return _schema(row)


def delete_scenario(db: Session, scenario_id: int):
    row = db.get(models.Scenario, scenario_id)
    if row is None:
        error(404, "Scenario not found")
    db.delete(row)
    commit(db)
