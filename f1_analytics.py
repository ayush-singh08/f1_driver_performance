"""F1 Analytics - Modularized re-export for backward compatibility."""

from __future__ import annotations

# Data models
from f1_analytics_models import LapSummary, SectorSummary, TelemetryTraces

# Utilities
from f1_analytics_utils import col_exists, driver_mask, get_first_or_none

# Lap analysis
from f1_analytics_lap import (
    compute_lap_summary,
    compute_teammate_lap_summary,
    compute_grid_finish_delta,
)

# Tire analysis
from f1_analytics_tire import (
    compute_tire_compounds,
    compute_tire_per_lap,
    compute_tire_stints,
)

# Driver and benchmarks
from f1_analytics_driver import (
    get_driver_name,
    compute_qualifying_benchmarks,
)

# Telemetry and consistency
from f1_analytics_telemetry import (
    compute_sector_summary,
    telemetry_for_best_lap,
    telemetry_for_reference_best_lap,
    compute_fp_top_speed,
    compute_consistency_series,
    compute_race_or_quali_telemetry,
)

# Legacy private function names for backward compatibility
_col_exists = col_exists
_driver_mask = driver_mask
_get_first_or_none = get_first_or_none

__all__ = [
    # Models
    "LapSummary",
    "SectorSummary",
    "TelemetryTraces",
    # Utilities
    "col_exists",
    "driver_mask",
    "get_first_or_none",
    "_col_exists",
    "_driver_mask",
    "_get_first_or_none",
    # Lap
    "compute_lap_summary",
    "compute_teammate_lap_summary",
    "compute_grid_finish_delta",
    # Tire
    "compute_tire_compounds",
    "compute_tire_per_lap",
    "compute_tire_stints",
    # Driver
    "get_driver_name",
    "compute_qualifying_benchmarks",
    # Telemetry
    "compute_sector_summary",
    "telemetry_for_best_lap",
    "telemetry_for_reference_best_lap",
    "compute_fp_top_speed",
    "compute_consistency_series",
    "compute_race_or_quali_telemetry",
]

