"""Time-dependent simulation, NOT an external live traffic data feed."""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import models
from database.session import get_db
from security.dependencies import get_current_user
from database.snapshot import get_snapshot
from schemas.live import DemoTrafficSnapshot
from services.demo_traffic import local_now, synthetic_demands
from services.traffic_service import simulate

router = APIRouter(prefix="/traffic", tags=["Demo traffic — Almaty"])


@router.get("/live", response_model=DemoTrafficSnapshot)
def live_demo(db: Session = Depends(get_db), user=Depends(get_current_user)):
    now = local_now()
    roads, demands, _ = get_snapshot(db)
    names = dict(db.execute(select(models.Intersection.code, models.Intersection.name)).all())
    return DemoTrafficSnapshot(
        city="Алматы",
        data_source="synthetic_simulation_not_city_sensors",
        is_real_time_data=False,
        updated_at=now,
        refresh_seconds=60,
        intersections=names,
        baseline=simulate(roads, synthetic_demands(demands, now)),
    )
