"""Data models for F1 analytics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import numpy as np


@dataclass(frozen=True)
class LapSummary:
    """Summary of lap performance metrics."""
    best_lap_time: Optional[Any]
    avg_quick_lap_time: Optional[Any]
    consistency_std: Optional[Any]


@dataclass(frozen=True)
class SectorSummary:
    """Summary of sector times (driver vs session best)."""
    sector1_time: Optional[Any]
    sector2_time: Optional[Any]
    sector3_time: Optional[Any]
    best_sector1_time: Optional[Any]
    best_sector2_time: Optional[Any]
    best_sector3_time: Optional[Any]


@dataclass(frozen=True)
class TelemetryTraces:
    """Telemetry data for speed and brake comparison."""
    distance_driver: np.ndarray
    speed_driver: np.ndarray
    distance_ref: np.ndarray
    speed_ref: np.ndarray
    brake_driver: Optional[np.ndarray] = None
    brake_ref: Optional[np.ndarray] = None
