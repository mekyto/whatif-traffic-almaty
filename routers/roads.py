from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from database.session import get_db
from security.dependencies import get_current_user, require_admin
from schemas.road import Road, RoadCreate, RoadUpdate
from services import road_service

router = APIRouter(prefix="/roads", tags=["Roads"])


@router.get("", response_model=list[Road])
def list_roads(source: str | None = Query(default=None), db: Session = Depends(get_db), user=Depends(get_current_user)):
    return road_service.list_roads(db, source)


@router.get("/{road_id}", response_model=Road)
def get_road(road_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return road_service.get_road(db, road_id)


@router.post("", response_model=Road, status_code=status.HTTP_201_CREATED)
def create_road(body: RoadCreate, db: Session = Depends(get_db), user=Depends(require_admin)):
    return road_service.create_road(db, body)


@router.patch("/{road_id}", response_model=Road)
def update_road(road_id: int, body: RoadUpdate, db: Session = Depends(get_db), user=Depends(require_admin)):
    return road_service.update_road(db, road_id, body)


@router.delete("/{road_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_road(road_id: int, db: Session = Depends(get_db), user=Depends(require_admin)):
    road_service.delete_road(db, road_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
