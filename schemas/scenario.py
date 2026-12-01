from typing import Literal

from pydantic import Field, model_validator

from schemas.common import StrictModel

ScenarioType = Literal["closure", "bus_lane", "traffic_light"]


class ScenarioCreate(StrictModel):
    name: str = Field(min_length=3, max_length=80)
    scenario_type: ScenarioType
    road_id: int = Field(gt=0)
    green_ratio: float | None = Field(default=None, ge=0.2, le=0.9)

    @model_validator(mode="after")
    def check_type_fields(self):
        if self.scenario_type == "traffic_light" and self.green_ratio is None:
            raise ValueError("traffic_light scenario requires green_ratio")
        if self.scenario_type != "traffic_light" and self.green_ratio is not None:
            raise ValueError("Only traffic_light scenarios may set green_ratio")
        return self


class Scenario(ScenarioCreate):
    id: int
    owner_id: int | None = None


class ScenarioUpdate(StrictModel):
    name: str | None = Field(default=None, min_length=3, max_length=80)
    green_ratio: float | None = Field(default=None, ge=0.2, le=0.9)
