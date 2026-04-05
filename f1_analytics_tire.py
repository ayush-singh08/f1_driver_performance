"""Tire strategy and compound analysis."""

from __future__ import annotations

from typing import Dict, List, Tuple

from f1_analytics_utils import col_exists


def compute_tire_compounds(session, driver_code: str) -> List[str]:
    """Get list of tire compounds used by the driver."""
    laps = session.laps.pick_drivers(driver_code)
    if not col_exists(laps, "Compound"):
        return []
    compounds = laps["Compound"].dropna().unique().tolist()
    return compounds


def compute_tire_per_lap(session, driver_code: str) -> Dict[int, str]:
    """Get tire compound for each lap number."""
    laps = session.laps.pick_drivers(driver_code)
    if not col_exists(laps, "Compound") or not col_exists(laps, "LapNumber"):
        return {}
    tire_dict = {}
    for _, lap in laps.iterrows():
        lap_num = lap.get("LapNumber")
        compound = lap.get("Compound")
        if lap_num is not None and compound is not None:
            tire_dict[int(lap_num)] = str(compound)
    return tire_dict


def compute_tire_stints(session, driver_code: str) -> List[Tuple[int, int, str]]:
    """
    Compute tire stints as list of (start_lap, end_lap, compound).
    Groups consecutive laps with same compound.
    """
    tire_dict = compute_tire_per_lap(session, driver_code)
    if not tire_dict:
        return []
    laps = sorted(tire_dict.keys())
    stints = []
    start = laps[0]
    current_comp = tire_dict[start]
    for lap in laps[1:]:
        if tire_dict[lap] != current_comp:
            stints.append((start, lap - 1, current_comp))
            start = lap
            current_comp = tire_dict[lap]
    stints.append((start, laps[-1], current_comp))
    return stints
