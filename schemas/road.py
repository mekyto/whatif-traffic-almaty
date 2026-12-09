from pydantic import Field, field_validator, model_validator

from schemas.common import StrictModel


class RoadCreate(StrictModel):
    name: str = Field(min_length=3, max_length=80)
    source: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    target: str = Field(min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    length_km: float = Field(gt=0, le=30)
    speed_kmh: int = Field(ge=10, le=120)
    lanes: int = Field(ge=1, le=8)
    capacity: int = Field(ge=100, le=10000, description="Cars per hour at the current signal setting")
    green_ratio: float = Field(ge=0.2, le=0.9, description="Share of signal cycle that is green")

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def endpoints_are_different(self):
        if self.source == self.target:
            raise ValueError("A road must connect two different nodes")
        return self


class Road(RoadCreate):
    id: int


class RoadUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=3, max_length=80)
    source: str | None = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    target: str | None = Field(default=None, min_length=1, max_length=20, pattern=r"^[A-Z][A-Z0-9_]*$")
    length_km: float | None = Field(default=None, gt=0, le=30)
    speed_kmh: int | None = Field(default=None, ge=10, le=120)
    lanes: int | None = Field(default=None, ge=1, le=8)
    capacity: int | None = Field(default=None, ge=100, le=10000)
    green_ratio: float | None = Field(default=None, ge=0.2, le=0.9)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None
