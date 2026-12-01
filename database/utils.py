from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session


def commit(db: Session):
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        # Never expose SQL, table contents or credentials to API clients.
        raise HTTPException(status_code=409, detail="Database constraint conflict") from exc
