from schemas.common import StrictModel


class RoadMetrics(StrictModel):
    road_id: int
    road_name: str
    source: str
    target: str
    capacity: int
    vehicles: int
    congestion_ratio: float
    status: str
    travel_minutes: float | None


class NetworkMetrics(StrictModel):
    total_demand: int
    served_vehicles: int
    unserved_vehicles: int
    congested_roads: int
    average_trip_minutes: float | None


class NetworkAnalysis(StrictModel):
    label: str
    metrics: NetworkMetrics
    roads: list[RoadMetrics]
    warnings: list[str]


class RoadChange(StrictModel):
    road_id: int
    road_name: str
    before_vehicles: int
    after_vehicles: int
    difference_vehicles: int


class ScenarioAnalysis(StrictModel):
    baseline: NetworkAnalysis
    scenario: NetworkAnalysis
    changes: list[RoadChange]
    difference_trip_minutes: float | None


class ComparisonEntry(StrictModel):
    scenario_id: int | None
    label: str
    metrics: NetworkMetrics
    difference_trip_minutes: float | None


class ComparisonResult(StrictModel):
    entries: list[ComparisonEntry]
    best_option: str
    note: str
