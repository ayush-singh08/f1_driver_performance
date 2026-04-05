"""Telemetry analysis and consistency metrics."""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from f1_analytics_models import SectorSummary, TelemetryTraces
from f1_analytics_utils import col_exists, get_first_or_none


def compute_sector_summary(session, driver_code: str) -> SectorSummary:
    """Compute sector times for driver and session bests."""
    laps = session.laps
    driver_best_lap = laps.pick_drivers(driver_code).pick_fastest()

    if col_exists(driver_best_lap, "Sector1Time"):
        s1 = get_first_or_none(driver_best_lap["Sector1Time"])
        s2 = get_first_or_none(driver_best_lap["Sector2Time"])
        s3 = get_first_or_none(driver_best_lap["Sector3Time"])
    else:
        s1 = s2 = s3 = None

    accurate = laps
    if col_exists(laps, "IsAccurate"):
        accurate = laps[laps["IsAccurate"] == True]  # noqa: E712

    b1 = accurate["Sector1Time"].min() if col_exists(accurate, "Sector1Time") and len(accurate) else None
    b2 = accurate["Sector2Time"].min() if col_exists(accurate, "Sector2Time") and len(accurate) else None
    b3 = accurate["Sector3Time"].min() if col_exists(accurate, "Sector3Time") and len(accurate) else None

    return SectorSummary(
        sector1_time=s1,
        sector2_time=s2,
        sector3_time=s3,
        best_sector1_time=b1,
        best_sector2_time=b2,
        best_sector3_time=b3,
    )


def telemetry_for_best_lap(session, driver_code: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Get distance, speed, and brake data for driver's best lap."""
    lap = session.laps.pick_drivers(driver_code).pick_fastest()
    tel = lap.get_car_data().add_distance()
    distance = tel["Distance"].to_numpy()
    speed = tel["Speed"].to_numpy()
    brake = tel["Brake"].astype(int).to_numpy()
    return distance, speed, brake


def telemetry_for_reference_best_lap(session) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Get distance, speed, and brake data for session fastest lap."""
    ref_lap = session.laps.pick_fastest()
    tel = ref_lap.get_car_data().add_distance()
    distance = tel["Distance"].to_numpy()
    speed = tel["Speed"].to_numpy()
    brake = tel["Brake"].astype(int).to_numpy()
    return distance, speed, brake


def compute_fp_top_speed(session, driver_code: str) -> Tuple[Optional[float], Optional[float]]:
    """Get maximum speed reached by driver and session max speed."""
    _, driver_speed, _ = telemetry_for_best_lap(session, driver_code)
    driver_top = float(np.nanmax(driver_speed)) if len(driver_speed) else None

    _, ref_speed, _ = telemetry_for_reference_best_lap(session)
    ref_top = float(np.nanmax(ref_speed)) if len(ref_speed) else None
    return driver_top, ref_top


def compute_consistency_series(session, driver_code: str, quick_laps_only: bool = True) -> Dict[str, Any]:
    """
    Get lap times across quick laps to measure consistency.
    Returns dict with lap_numbers and lap_times_sec arrays.
    """
    empty = {"lap_numbers": np.array([], dtype=int), "lap_times_sec": np.array([], dtype=float)}
    try:
        laps = session.laps.pick_drivers(driver_code)
        if quick_laps_only:
            laps = laps.pick_quicklaps()

        if col_exists(laps, "IsAccurate"):
            laps = laps[laps["IsAccurate"] == True]  # noqa: E712

        if "LapNumber" not in laps.columns or "LapTime" not in laps.columns or len(laps) == 0:
            return empty

        ln = pd.to_numeric(laps["LapNumber"], errors="coerce")
        lt = pd.Series(laps["LapTime"], index=laps.index)
        if pd.api.types.is_timedelta64_dtype(lt):
            sec = lt.dt.total_seconds()
        else:
            sec = pd.to_timedelta(lt, errors="coerce").dt.total_seconds()

        mask = ln.notna() & sec.notna() & np.isfinite(sec.to_numpy(dtype=float, copy=False))
        if not bool(mask.any()):
            return empty

        temp = pd.DataFrame({"ln": ln[mask], "sec": sec[mask]}).dropna()
        temp = temp.sort_values("ln")
        if len(temp) == 0:
            return empty
        return {
            "lap_numbers": temp["ln"].astype(int).to_numpy(),
            "lap_times_sec": temp["sec"].astype(float).to_numpy(),
        }
    except Exception:
        return empty


def compute_race_or_quali_telemetry(session, driver_code: str, include_brake: bool) -> TelemetryTraces:
    """
    Combine driver telemetry with reference best lap for comparison.
    """
    d_ref, s_ref, b_ref = telemetry_for_reference_best_lap(session)
    d_drv, s_drv, b_drv = telemetry_for_best_lap(session, driver_code)
    return TelemetryTraces(
        distance_driver=d_drv,
        speed_driver=s_drv,
        distance_ref=d_ref,
        speed_ref=s_ref,
        brake_driver=b_drv if include_brake else None,
        brake_ref=b_ref if include_brake else None,
    )
