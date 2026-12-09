from pydantic import Field, model_validator

from schemas.common import StrictModel


class DemandCreate(StrictModel):
    origin: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    destination: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    vehicles: int = Field(ge=1, le=10000, description="Number of cars per hour")

    @model_validator(mode="after")
    def different_nodes(self):
        if self.origin == self.destination:
            raise ValueError("Origin and destination must be different")
        return self


class Demand(DemandCreate):
    id: int


class DemandUpdate(StrictModel):
    origin: str | None = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    destination: str | None = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    vehicles: int | None = Field(default=None, ge=1, le=10000)
