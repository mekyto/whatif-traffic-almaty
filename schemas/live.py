from datetime import datetime

from schemas.analysis import NetworkAnalysis
from schemas.common import StrictModel


class DemoTrafficSnapshot(StrictModel):
    city: str
    data_source: str
    is_real_time_data: bool
    updated_at: datetime
    refresh_seconds: int
    intersections: dict[str, str]
    baseline: NetworkAnalysis
