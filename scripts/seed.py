"""Run once after the first migration. Re-running never overwrites user data."""
from sqlalchemy import func, select

from data.sample_data import DEMANDS, INTERSECTIONS, ROADS
from database import models
from database.session import get_session_factory
from database.utils import commit


def seed(db):
    if db.scalar(select(func.count()).select_from(models.Intersection)) == 0:
        db.add_all([models.Intersection(code=k, name=v) for k, v in INTERSECTIONS.items()])
        db.flush()
    if db.scalar(select(func.count()).select_from(models.Road)) == 0:
        db.add_all([models.Road(**{k: v for k, v in row.items() if k != "id"}) for row in ROADS])
        db.flush()
    if db.scalar(select(func.count()).select_from(models.Demand)) == 0:
        db.add_all([models.Demand(**{k: v for k, v in row.items() if k != "id"}) for row in DEMANDS])
    commit(db)


def main():
    with get_session_factory()() as session:
        seed(session)
    print("Database seeded if empty. Existing roads/scenarios were not overwritten.")


if __name__ == "__main__":
    main()
