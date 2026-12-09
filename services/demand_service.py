from sqlalchemy import select
from sqlalchemy.orm import Session

from database import models
from database.snapshot import get_snapshot
from database.utils import commit
from schemas.demand import Demand, DemandCreate, DemandUpdate
from services.helpers import checked_patch, error, nodes


def _schema(row: models.Demand) -> Demand:
    return Demand.model_validate(row, from_attributes=True)


def _check_nodes(db: Session, origin: str, destination: str):
    if origin == destination:
        error(422, "Origin and destination must be different")
    all_roads, _, _ = get_snapshot(db)
    known_nodes = nodes(all_roads)
    if origin not in known_nodes or destination not in known_nodes:
        error(400, "Origin and destination must be existing road network nodes")


def list_demands(db: Session):
    return [_schema(r) for r in db.scalars(select(models.Demand).order_by(models.Demand.id))]


def get_demand(db: Session, demand_id: int):
    row = db.get(models.Demand, demand_id)
    if row is None:
        error(404, "Demand not found")
    return _schema(row)


def create_demand(db: Session, data: DemandCreate):
    _check_nodes(db, data.origin, data.destination)
    row = models.Demand(**data.model_dump())
    db.add(row)
    commit(db)
    return _schema(row)


def update_demand(db: Session, demand_id: int, patch: DemandUpdate):
    changes = checked_patch(patch)
    row = db.get(models.Demand, demand_id)
    if row is None:
        error(404, "Demand not found")
    fields = {**_schema(row).model_dump(), **changes}
    _check_nodes(db, fields["origin"], fields["destination"])
    candidate = Demand(**fields)
    for field, value in changes.items():
        setattr(row, field, value)
    commit(db)
    return _schema(row)


def delete_demand(db: Session, demand_id: int):
    row = db.get(models.Demand, demand_id)
    if row is None:
        error(404, "Demand not found")
    db.delete(row)
    commit(db)
