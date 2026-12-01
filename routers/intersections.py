"""Reference entities expose the one-to-many relationship visibly in Swagger."""
from fastapi import APIRouter, Depends, Response, status
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import models
from database.session import get_db
from security.dependencies import get_current_user, require_admin
from database.utils import commit
from schemas.common import StrictModel
from services.helpers import error

router = APIRouter(prefix="/intersections", tags=["Intersections / Relations"])


class IntersectionSchema(StrictModel):
    code: str = Field(pattern=r"^[A-Z][A-Z0-9_]*$", min_length=1, max_length=20)
    name: str = Field(min_length=3, max_length=140)


class IntersectionDetails(IntersectionSchema):
    connected_road_ids: list[int]


@router.get("", response_model=list[IntersectionSchema])
def list_intersections(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return [IntersectionSchema.model_validate(i, from_attributes=True)
            for i in db.scalars(select(models.Intersection).order_by(models.Intersection.code))]


@router.get("/{code}", response_model=IntersectionDetails)
def get_intersection(code: str, db: Session = Depends(get_db), user=Depends(get_current_user)):
    node = db.get(models.Intersection, code)
    if node is None:
        error(404, "Intersection not found")
    roads = db.scalars(select(models.Road.id).where(
        (models.Road.source == code) | (models.Road.target == code)
    )).all()
    return IntersectionDetails(code=node.code, name=node.name, connected_road_ids=sorted(roads))


@router.post("", response_model=IntersectionSchema, status_code=status.HTTP_201_CREATED)
def create_intersection(body: IntersectionSchema, db: Session = Depends(get_db), user=Depends(require_admin)):
    if db.get(models.Intersection, body.code) is not None:
        error(409, "Intersection code already exists")
    node = models.Intersection(**body.model_dump())
    db.add(node)
    commit(db)
    return IntersectionSchema.model_validate(node, from_attributes=True)


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT)
def delete_intersection(code: str, db: Session = Depends(get_db), user=Depends(require_admin)):
    node = db.get(models.Intersection, code)
    if node is None:
        error(404, "Intersection not found")
    if db.scalar(select(models.Road.id).where(
        (models.Road.source == code) | (models.Road.target == code)
    )) is not None or db.scalar(select(models.Demand.id).where(
        (models.Demand.origin == code) | (models.Demand.destination == code)
    )) is not None:
        error(409, "Cannot delete an intersection referenced by roads or demands")
    db.delete(node)
    commit(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
