from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from database.session import get_db
from security.dependencies import get_current_user, check_scenario_access
from schemas.analysis import ComparisonResult, NetworkAnalysis
from services import traffic_service

router = APIRouter(prefix="/analysis", tags=["Traffic analysis"])


@router.get("/baseline", response_model=NetworkAnalysis)
def baseline(
    demo_live: bool = Query(default=False, description="Synthetic time-varying DEMO demand"),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    return traffic_service.get_baseline(db, demo_live=demo_live)


@router.get("/compare", response_model=ComparisonResult)
def compare(
    scenario_ids: list[int] = Query(description="Repeat query parameter for each scenario"),
    demo_live: bool = Query(default=False),
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    for scenario_id in scenario_ids:
        check_scenario_access(db, scenario_id, user)
    return traffic_service.compare_scenarios(db, scenario_ids, demo_live=demo_live)
