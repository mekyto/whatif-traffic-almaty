from fastapi import HTTPException


def error(status: int, message: str):
    raise HTTPException(status_code=status, detail=message)


def checked_patch(patch):
    changes = patch.model_dump(exclude_unset=True)
    if not changes:
        error(400, "PATCH body must include at least one field")
    if any(value is None for value in changes.values()):
        error(422, "PATCH fields cannot be null")
    return changes


def nodes(roads):
    return {n for road in roads.values() for n in (road.source, road.target)}


def ensure_valid_demand_nodes(demands, road_map):
    active_nodes = nodes(road_map)
    for demand in demands.values():
        if demand.origin not in active_nodes or demand.destination not in active_nodes:
            error(409, "Road change would leave an existing demand endpoint without any road")
