"""FastF1 data models and constants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple


@dataclass(frozen=True)
class EventInfo:
    """F1 race event information."""
    event_name: str
    official_name: str


# Mapping of FastF1 session names to abbreviated codes
SESSION_CODE_MAP: List[Tuple[str, str]] = [
    ("Practice 1", "FP1"),
    ("Practice 2", "FP2"),
    ("Practice 3", "FP3"),
    ("Qualifying", "Q"),
    ("Race", "R"),
    ("Sprint", "S"),
    ("Sprint Shootout", "SQ"),
]
