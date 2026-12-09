"""Live congestion from 2GIS Routing API (traffic_mode=jam). Falls back to None on any failure."""
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from statistics import median

import httpx

from data.sample_data import ROADS

log = logging.getLogger(__name__)

URL = "https://routing.api.2gis.com/routing/7.0.0/global"
TTL_SECONDS = 120

COORDS = {
    "A": (43.2401, 76.9347),
    "B": (43.2396, 76.9227),
    "C": (43.2390, 76.9089),
    "D": (43.2353, 76.9351),
    "E": (43.2348, 76.9232),
    "F": (43.2342, 76.9094),
    "G": (43.2521, 76.9342),
    "H": (43.2517, 76.9221),
    "I": (43.2512, 76.9081),
}

_cache = {"at": 0.0, "data": None}


def api_key() -> str:
    return os.getenv("DGIS_API_KEY", "").strip()


def _route(client: httpx.Client, key: str, road: dict) -> tuple[int, dict]:
    (lat1, lon1), (lat2, lon2) = COORDS[road["source"]], COORDS[road["target"]]
    response = client.post(URL, params={"key": key}, json={
        "points": [{"type": "stop", "lon": lon1, "lat": lat1}, {"type": "stop", "lon": lon2, "lat": lat2}],
        "transport": "driving",
        "route_mode": "fastest",
        "traffic_mode": "jam",
    })
    response.raise_for_status()
    best = response.json()["result"][0]
    distance_m, duration_s = best["total_distance"], max(best["total_duration"], 1)
    free_flow_s = distance_m / 1000 / road["speed_kmh"] * 3600
    return road["id"], {
        "distance_m": distance_m,
        "duration_s": duration_s,
        "speed_kmh": round(distance_m / duration_s * 3.6, 1),
        "congestion_ratio": round(duration_s / max(free_flow_s, 1), 2),
    }


def road_conditions() -> dict[int, dict] | None:
    key = api_key()
    if not key:
        return None
    if _cache["data"] is not None and time.time() - _cache["at"] < TTL_SECONDS:
        return _cache["data"]
    try:
        with httpx.Client(timeout=8, trust_env=False) as client, ThreadPoolExecutor(max_workers=6) as pool:
            data = dict(pool.map(lambda r: _route(client, key, r), ROADS))
    except Exception as exc:
        log.warning("2GIS unavailable, using synthetic traffic: %s", exc)
        return None
    _cache.update(at=time.time(), data=data)
    return data


def live_multiplier() -> float | None:
    data = road_conditions()
    if not data:
        return None
    return min(max(median(d["congestion_ratio"] for d in data.values()), 0.5), 2.0)
