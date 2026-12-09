"""Time-dependent DEMONSTRATION demand, not sensor or commercial traffic data."""

from datetime import datetime
from math import sin
from zoneinfo import ZoneInfo

from services.dgis_traffic import live_multiplier

ALMATY = ZoneInfo("Asia/Almaty")


def local_now() -> datetime:
    return datetime.now(ALMATY)


def demand_multiplier(now: datetime) -> float:
    """Simple weekday / rush-hour curve (illustrative, not calibrated)."""
    h = now.hour + now.minute / 60.0
    if 7 <= h < 10:
        factor = 1.36
    elif 17 <= h < 20:
        factor = 1.49
    elif 10 <= h < 17:
        factor = 1.08
    elif 20 <= h < 23:
        factor = 0.81
    else:
        factor = 0.56
    if now.weekday() >= 5:
        factor *= 0.83
    return factor


def synthetic_demands(demands: dict, now: datetime | None = None, multiplier: float | None = None) -> dict:
    """Provide per-minute (stable within minute) synthetic traffic levels.

    No random dependency means baseline and scenario results are comparable
    if requested within the same minute. It is not live city traffic data.
    """
    if now is None and multiplier is None:
        multiplier = live_multiplier()
    now = now or local_now()
    minute_bucket = int(now.timestamp() // 60)
    base = multiplier or demand_multiplier(now)
    result = {}
    for demand_id, demand in demands.items():
        fluctuation = 1.0 + 0.065 * sin(minute_bucket * 0.89 + demand_id * 1.37)
        result[demand_id] = demand.model_copy(
            update={"vehicles": max(1, round(demand.vehicles * base * fluctuation))}
        )
    return result
