"""Lap-based performance analysis functions."""

from __future__ import annotations

from typing import Optional, Tuple

from f1_analytics_models import LapSummary
from f1_analytics_utils import col_exists, driver_mask, get_first_or_none


def compute_lap_summary(session, driver_code: str) -> LapSummary:
    """Compute best lap time, average quick lap time, and consistency for a driver."""
    laps = session.laps

    driver_laps = laps.pick_drivers(driver_code)
    best_lap = driver_laps.pick_fastest()
    best_lap_time = get_first_or_none(best_lap["LapTime"] if col_exists(best_lap, "LapTime") else None)

    quick = driver_laps.pick_quicklaps()
    if col_exists(quick, "IsAccurate"):
        quick = quick[quick["IsAccurate"] == True]  # noqa: E712

    avg_quick_lap_time = quick["LapTime"].mean() if len(quick) else None
    consistency_std = quick["LapTime"].std() if len(quick) else None
    return LapSummary(
        best_lap_time=best_lap_time,
        avg_quick_lap_time=avg_quick_lap_time,
        consistency_std=consistency_std,
    )


def compute_teammate_lap_summary(session, driver_code: str) -> Tuple[Optional[str], Optional[LapSummary]]:
    """
    Find teammate and compute their lap summary.
    Returns (teammate_driver_code, teammate_lap_summary) or (None, None) if unavailable.
    """
    results = session.results
    if not col_exists(results, "Abbreviation"):
        return None, None

    mask = driver_mask(results, driver_code)
    if mask is None or mask.sum() == 0:
        return None, None

    team_col = None
    if col_exists(results, "TeamId"):
        team_col = "TeamId"
    elif col_exists(results, "TeamName"):
        team_col = "TeamName"
    else:
        return None, None

    driver_team_val = get_first_or_none(results.loc[mask, team_col])
    if driver_team_val is None:
        return None, None

    teammate_rows = results[
        (results[team_col] == driver_team_val) & (results["Abbreviation"].astype(str) != driver_code)
    ]
    teammate_candidates = sorted([str(x) for x in teammate_rows["Abbreviation"].dropna().unique()])
    if not teammate_candidates:
        return None, None

    teammate_code = teammate_candidates[0]
    return teammate_code, compute_lap_summary(session, teammate_code)


def compute_grid_finish_delta(session, driver_code: str) -> Tuple[Optional[float], Optional[float]]:
    """
    Compute grid position and finish position.
    Returns (grid_position, finish_position) or partial if one unavailable.
    """
    import numpy as np
    
    results = session.results
    grid_col = "GridPosition" if col_exists(results, "GridPosition") else None
    pos_col = "Position" if col_exists(results, "Position") else None
    if grid_col is None or pos_col is None:
        return None, None

    mask = driver_mask(results, driver_code)
    if mask is None or mask.sum() == 0:
        return None, None

    grid = get_first_or_none(results.loc[mask, grid_col])
    pos = get_first_or_none(results.loc[mask, pos_col])

    try:
        grid_f = float(grid)
        pos_f = float(pos)
        if grid_f < 0 or np.isnan(grid_f):
            return None, pos_f
        if np.isnan(pos_f):
            return grid_f, None
        return grid_f, pos_f
    except Exception:
        return None, None
