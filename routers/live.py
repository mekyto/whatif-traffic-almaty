"""Traffic snapshot: 2GIS live congestion when DGIS_API_KEY works, otherwise synthetic simulation."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import models
from database.session import get_db
from security.dependencies import get_current_user
from database.snapshot import get_snapshot
from schemas.live import DemoTrafficSnapshot
from services.demo_traffic import local_now, synthetic_demands
from services.dgis_traffic import live_multiplier, road_conditions
from services.traffic_service import simulate

router = APIRouter(prefix="/traffic", tags=["Demo traffic — Almaty"])


@router.get("/live", response_model=DemoTrafficSnapshot)
def live_demo(demo_live: bool = Query(default=True), db: Session = Depends(get_db), user=Depends(get_current_user)):
    now = local_now()
    roads, demands, _ = get_snapshot(db)
    names = dict(db.execute(select(models.Intersection.code, models.Intersection.name)).all())
    multiplier = live_multiplier() if demo_live else None
    real = multiplier is not None
    return DemoTrafficSnapshot(
        city="Алматы",
        data_source="2gis_routing_api_jam" if real else "synthetic_simulation_not_city_sensors",
        is_real_time_data=real,
        road_conditions=road_conditions() if real else None,
        updated_at=now,
        refresh_seconds=60,
        intersections=names,
        baseline=simulate(roads, synthetic_demands(demands, now, multiplier) if demo_live else demands),
    )
