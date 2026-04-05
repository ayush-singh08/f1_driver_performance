"""Driver identification and benchmark queries."""

from __future__ import annotations

from typing import Any, Tuple

from f1_analytics_utils import col_exists, driver_mask, get_first_or_none


def get_driver_name(session, driver_code: str) -> str:
    """Get full name of driver from session results."""
    results = session.results
    if not col_exists(results, "Abbreviation"):
        return driver_code
    mask = driver_mask(results, driver_code)
    if mask is None or mask.sum() == 0:
        return driver_code
    name = get_first_or_none(results.loc[mask, "FullName"])
    if name is None:
        name = get_first_or_none(results.loc[mask, "Driver"])
    return str(name) if name else driver_code


def compute_qualifying_benchmarks(session) -> Tuple[Any, Any]:
    """Get pole position time and driver code."""
    pole_lap = session.laps.pick_fastest()
    pole_time = get_first_or_none(pole_lap["LapTime"])
    pole_driver = get_first_or_none(pole_lap["Driver"] if col_exists(pole_lap, "Driver") else None)
    if pole_driver is None and col_exists(pole_lap, "Abbreviation"):
        pole_driver = get_first_or_none(pole_lap["Abbreviation"])
    return pole_time, pole_driver
