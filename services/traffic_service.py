from heapq import heappop, heappush

from database.snapshot import get_snapshot
from sqlalchemy.orm import Session
from schemas.analysis import (
    ComparisonEntry,
    ComparisonResult,
    NetworkAnalysis,
    NetworkMetrics,
    RoadChange,
    RoadMetrics,
    ScenarioAnalysis,
)
from schemas.scenario import Scenario
from services.helpers import error
from services.demo_traffic import synthetic_demands

BATCH_SIZE = 50


def _capacity(road, scenario: Scenario | None) -> int:
    if scenario is None or road.id != scenario.road_id:
        return road.capacity
    if scenario.scenario_type == "closure":
        return 0
    if scenario.scenario_type == "bus_lane":
        return round(road.capacity * (road.lanes - 1) / road.lanes)
    return round(road.capacity * scenario.green_ratio / road.green_ratio)


def _travel_time(road, volume: int, capacity: int) -> float:
    free_flow_minutes = road.length_km / road.speed_kmh * 60
    return free_flow_minutes * (1 + 0.8 * (volume / capacity) ** 2)


def _shortest_path(origin, destination, adjacency, roads, capacities, volumes):
    queue = [(0.0, origin, ())]
    shortest = {origin: 0.0}
    while queue:
        cost, node, path = heappop(queue)
        if cost > shortest[node] + 1e-9:
            continue
        if node == destination:
            return path
        for neighbor, road_id in adjacency.get(node, []):
            edge_cost = _travel_time(roads[road_id], volumes[road_id], capacities[road_id])
            candidate = cost + edge_cost
            if candidate < shortest.get(neighbor, float("inf")) - 1e-9:
                shortest[neighbor] = candidate
                heappush(queue, (candidate, neighbor, path + (road_id,)))
    return None


def simulate(roads: dict, demands: dict, scenario: Scenario | None = None) -> NetworkAnalysis:
    capacities = {road_id: _capacity(road, scenario) for road_id, road in roads.items()}
    volumes = {road_id: 0 for road_id in roads}
    adjacency: dict[str, list[tuple[str, int]]] = {}
    for road in roads.values():
        if capacities[road.id] == 0:
            continue
        adjacency.setdefault(road.source, []).append((road.target, road.id))
        adjacency.setdefault(road.target, []).append((road.source, road.id))
    for neighbors in adjacency.values():
        neighbors.sort()

    remaining = {d.id: d.vehicles for d in demands.values()}
    served = 0
    unserved = 0
    while any(remaining.values()):
        for demand in sorted(demands.values(), key=lambda d: d.id):
            batch = min(BATCH_SIZE, remaining[demand.id])
            if batch == 0:
                continue
            path = _shortest_path(
                demand.origin, demand.destination, adjacency, roads, capacities, volumes
            )
            if path is None:
                unserved += batch
            else:
                served += batch
                for road_id in path:
                    volumes[road_id] += batch
            remaining[demand.id] -= batch

    road_results = []
    total_vehicle_minutes = 0.0
    congested_count = 0
    for road in sorted(roads.values(), key=lambda r: r.id):
        cap = capacities[road.id]
        volume = volumes[road.id]
        if cap == 0:
            ratio, travel_time, status = 0.0, None, "closed"
        else:
            ratio = volume / cap
            travel_time = _travel_time(road, volume, cap)
            total_vehicle_minutes += volume * travel_time
            if ratio >= 1:
                status = "congested"
                congested_count += 1
            elif ratio >= 0.7:
                status = "busy"
            else:
                status = "free"
        road_results.append(RoadMetrics(
            road_id=road.id, road_name=road.name,
            source=road.source, target=road.target, capacity=cap,
            vehicles=volume, congestion_ratio=round(ratio, 3),
            status=status, travel_minutes=round(travel_time, 2) if travel_time is not None else None,
        ))

    warnings = []
    if scenario and scenario.scenario_type == "closure":
        warnings.append(f"{roads[scenario.road_id].name} is closed; routes were recalculated")
    if scenario and scenario.scenario_type == "bus_lane":
        warnings.append("Bus benefits are not modeled: only car capacity and car travel time change")
    if unserved:
        warnings.append(f"{unserved} cars/hour could not find any connected route")
    return NetworkAnalysis(
        label=scenario.name if scenario else "Baseline (no changes)",
        metrics=NetworkMetrics(
            total_demand=sum(d.vehicles for d in demands.values()),
            served_vehicles=served,
            unserved_vehicles=unserved,
            congested_roads=congested_count,
            average_trip_minutes=round(total_vehicle_minutes / served, 2) if served else None,
        ),
        roads=road_results,
        warnings=warnings,
    )


def get_baseline(db: Session, demo_live: bool = False):
    roads, demands, _ = get_snapshot(db)
    if demo_live:
        demands = synthetic_demands(demands)
    return simulate(roads, demands)


def get_scenario_analysis(db: Session, scenario_id: int, demo_live: bool = False):
    roads, demands, scenarios = get_snapshot(db)
    if demo_live:
        demands = synthetic_demands(demands)
    scenario = scenarios.get(scenario_id)
    if scenario is None:
        error(404, "Scenario not found")
    baseline = simulate(roads, demands)
    changed = simulate(roads, demands, scenario)
    before = {r.road_id: r for r in baseline.roads}
    changes = [RoadChange(
        road_id=r.road_id, road_name=r.road_name,
        before_vehicles=before[r.road_id].vehicles,
        after_vehicles=r.vehicles,
        difference_vehicles=r.vehicles - before[r.road_id].vehicles,
    ) for r in changed.roads if r.vehicles != before[r.road_id].vehicles]
    changes.sort(key=lambda r: (-abs(r.difference_vehicles), r.road_id))
    diff = _difference(baseline.metrics.average_trip_minutes, changed.metrics.average_trip_minutes)
    return ScenarioAnalysis(baseline=baseline, scenario=changed, changes=changes, difference_trip_minutes=diff)


def _difference(baseline: float | None, current: float | None) -> float | None:
    if baseline is None or current is None:
        return None
    return round(current - baseline, 2)


def compare_scenarios(db: Session, ids: list[int], demo_live: bool = False):
    if not ids or len(ids) > 10:
        error(400, "Choose between 1 and 10 scenarios")
    if len(ids) != len(set(ids)):
        error(400, "Scenario IDs must be unique")
    roads, demands, scenarios = get_snapshot(db)
    if demo_live:
        demands = synthetic_demands(demands)
    missing = [i for i in ids if i not in scenarios]
    if missing:
        error(404, f"Scenario IDs not found: {missing}")
    baseline = simulate(roads, demands)
    entries = [ComparisonEntry(
        scenario_id=None, label=baseline.label,
        metrics=baseline.metrics, difference_trip_minutes=0.0,
    )]
    for scenario_id in ids:
        result = simulate(roads, demands, scenarios[scenario_id])
        entries.append(ComparisonEntry(
            scenario_id=scenario_id, label=result.label, metrics=result.metrics,
            difference_trip_minutes=_difference(
                baseline.metrics.average_trip_minutes, result.metrics.average_trip_minutes
            ),
        ))

    best = min(entries, key=lambda e: (
        e.metrics.unserved_vehicles,
        e.metrics.average_trip_minutes if e.metrics.average_trip_minutes is not None else float("inf"),
        e.metrics.congested_roads,
    ))
    return ComparisonResult(
        entries=entries, best_option=best.label,
        note="Best = fewest unserved cars, then lowest average car trip time. "
             "Demo model, not real-world traffic prediction.",
    )
