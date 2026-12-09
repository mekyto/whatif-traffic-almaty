from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from database.session import get_db
from security.dependencies import get_current_user, require_admin
from schemas.demand import Demand, DemandCreate, DemandUpdate
from services import demand_service

router = APIRouter(prefix="/demands", tags=["Travel demand"])


@router.get("", response_model=list[Demand])
def list_demands(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return demand_service.list_demands(db)


@router.get("/{demand_id}", response_model=Demand)
def get_demand(demand_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return demand_service.get_demand(db, demand_id)


@router.post("", response_model=Demand, status_code=status.HTTP_201_CREATED)
def create_demand(body: DemandCreate, db: Session = Depends(get_db), user=Depends(require_admin)):
    return demand_service.create_demand(db, body)


@router.patch("/{demand_id}", response_model=Demand)
def update_demand(demand_id: int, body: DemandUpdate, db: Session = Depends(get_db), user=Depends(require_admin)):
    return demand_service.update_demand(db, demand_id, body)


@router.delete("/{demand_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_demand(demand_id: int, db: Session = Depends(get_db), user=Depends(require_admin)):
    demand_service.delete_demand(db, demand_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
