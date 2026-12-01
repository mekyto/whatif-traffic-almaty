"""Read consistent database state into the unchanged traffic simulator.

The core algorithm does not know SQLAlchemy and can still be explained simply.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import models
from schemas.demand import Demand
from schemas.road import Road
from schemas.scenario import Scenario


def get_snapshot(db: Session):
    # Each HTTP request has its own session. The snapshot is used only for that calculation.
    roads = {
        obj.id: Road.model_validate(obj, from_attributes=True)
        for obj in db.scalars(select(models.Road).order_by(models.Road.id))
    }
    demands = {
        obj.id: Demand.model_validate(obj, from_attributes=True)
        for obj in db.scalars(select(models.Demand).order_by(models.Demand.id))
    }
    scenarios = {
        obj.id: Scenario.model_validate(obj, from_attributes=True)
        for obj in db.scalars(select(models.Scenario).order_by(models.Scenario.id))
    }
    return roads, demands, scenarios
