from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from database import models
from database.utils import commit
from schemas.road import Road, RoadCreate, RoadUpdate
from services.helpers import checked_patch, ensure_valid_demand_nodes, error
from database.snapshot import get_snapshot


def _schema(row: models.Road) -> Road:
    return Road.model_validate(row, from_attributes=True)


def _unique(db: Session, road: RoadCreate | Road, exclude: int | None = None):
    stmt = select(models.Road).where(or_(
        func.lower(models.Road.name) == road.name.lower(),
        and_(models.Road.source == road.source, models.Road.target == road.target),
        and_(models.Road.source == road.target, models.Road.target == road.source),
    ))
    for existing in db.scalars(stmt):
        if existing.id != exclude:
            error(409, "A road with this name or between these nodes already exists")


def _valid_nodes(db: Session, source: str, target: str):
    known = set(db.scalars(select(models.Intersection.code)))
    if source not in known or target not in known:
        error(400, "Road endpoints must exist in /intersections")


def list_roads(db: Session, source: str | None = None):
    stmt = select(models.Road).order_by(models.Road.id)
    if source:
        stmt = stmt.where(or_(models.Road.source == source, models.Road.target == source))
    return [_schema(r) for r in db.scalars(stmt)]


def get_road(db: Session, road_id: int):
    row = db.get(models.Road, road_id)
    if row is None:
        error(404, "Road not found")
    return _schema(row)


def create_road(db: Session, data: RoadCreate):
    _valid_nodes(db, data.source, data.target)
    _unique(db, data)
    row = models.Road(**data.model_dump())
    db.add(row)
    commit(db)
    return _schema(row)


def update_road(db: Session, road_id: int, patch: RoadUpdate):
    changes = checked_patch(patch)
    row = db.get(models.Road, road_id)
    if row is None:
        error(404, "Road not found")
    candidate = {**_schema(row).model_dump(), **changes}
    if candidate["source"] == candidate["target"]:
        error(422, "A road must connect two different nodes")
    updated = Road(**candidate)
    _valid_nodes(db, updated.source, updated.target)
    _unique(db, updated, exclude=road_id)
    if updated.lanes < 2 and db.scalar(select(models.Scenario.id).where(
        models.Scenario.road_id == road_id, models.Scenario.scenario_type == "bus_lane"
    )) is not None:
        error(409, "This road has a bus_lane scenario and must keep at least 2 lanes")
    roads, demands, _ = get_snapshot(db)
    roads[road_id] = updated
    ensure_valid_demand_nodes(demands, roads)
    for key, value in changes.items():
        setattr(row, key, value)
    commit(db)
    return _schema(row)


def delete_road(db: Session, road_id: int):
    row = db.get(models.Road, road_id)
    if row is None:
        error(404, "Road not found")
    if db.scalar(select(models.Scenario.id).where(models.Scenario.road_id == road_id)) is not None:
        error(409, "Delete scenarios referencing this road first")
    roads, demands, _ = get_snapshot(db)
    del roads[road_id]
    ensure_valid_demand_nodes(demands, roads)
    db.delete(row)
    commit(db)
