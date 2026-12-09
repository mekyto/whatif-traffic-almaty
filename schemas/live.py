from datetime import datetime

from schemas.analysis import NetworkAnalysis
from schemas.common import StrictModel


class RoadCondition(StrictModel):
    distance_m: int
    duration_s: int
    speed_kmh: float
    congestion_ratio: float


class DemoTrafficSnapshot(StrictModel):
    city: str
    data_source: str
    is_real_time_data: bool
    updated_at: datetime
    refresh_seconds: int
    intersections: dict[str, str]
    baseline: NetworkAnalysis
    road_conditions: dict[int, RoadCondition] | None = None
