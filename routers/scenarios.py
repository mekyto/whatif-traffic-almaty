from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from database.session import get_db
from security.dependencies import get_current_user, check_scenario_access
from schemas.analysis import ScenarioAnalysis
from schemas.scenario import Scenario, ScenarioCreate, ScenarioType, ScenarioUpdate
from services import scenario_service, traffic_service

router = APIRouter(prefix="/scenarios", tags=["Scenarios"])


@router.get("", response_model=list[Scenario])
def list_scenarios(
    scenario_type: ScenarioType | None = Query(default=None), db: Session = Depends(get_db), user=Depends(get_current_user)
):
    return scenario_service.list_scenarios(db, scenario_type, user=user)


@router.get("/{scenario_id}", response_model=Scenario)
def get_scenario(scenario_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    check_scenario_access(db, scenario_id, user)
    return scenario_service.get_scenario(db, scenario_id)


@router.post("", response_model=Scenario, status_code=status.HTTP_201_CREATED)
def create_scenario(body: ScenarioCreate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return scenario_service.create_scenario(db, body, owner_id=user.id)


@router.patch("/{scenario_id}", response_model=Scenario)
def update_scenario(scenario_id: int, body: ScenarioUpdate, db: Session = Depends(get_db), user=Depends(get_current_user)):
    check_scenario_access(db, scenario_id, user)
    return scenario_service.update_scenario(db, scenario_id, body)


@router.delete("/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_scenario(scenario_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    check_scenario_access(db, scenario_id, user)
    scenario_service.delete_scenario(db, scenario_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{scenario_id}/analysis", response_model=ScenarioAnalysis)
def analyze_scenario(
    scenario_id: int,
    demo_live: bool = Query(default=False, description="Synthetic time-dependent demo demand"),
    db: Session = Depends(get_db), user=Depends(get_current_user),
):
    check_scenario_access(db, scenario_id, user)
    return traffic_service.get_scenario_analysis(db, scenario_id, demo_live=demo_live)
