"""FastF1 data service for loading F1 analysis data."""

import os
from typing import Dict, List, Optional

import fastf1

from f1_fastf1_models import EventInfo, SESSION_CODE_MAP


class FastF1Service:
    """Service for accessing FastF1 data and managing cache."""

    def __init__(self, cache_dir: Optional[str] = None) -> None:
        """Initialize FastF1 cache and service."""
        if cache_dir is None:
            cache_dir = os.path.join(os.path.expanduser("~"), ".fastf1_cache")
        os.makedirs(cache_dir, exist_ok=True)
        fastf1.Cache.enable_cache(cache_dir)

    def get_event_schedule(self, year: int):
        """Get F1 event schedule for a given year."""
        return fastf1.get_event_schedule(year)

    def get_events(self, year: int) -> List[EventInfo]:
        """Get list of F1 events for a given year."""
        schedule = self.get_event_schedule(year)
        if "F1ApiSupport" in schedule.columns:
            schedule = schedule[schedule["F1ApiSupport"] == True]  # noqa: E712
        events: Dict[str, EventInfo] = {}
        for _, row in schedule.iterrows():
            event_name = str(row["EventName"])
            official_name = str(row.get("OfficialEventName", row["EventName"]))
            events[event_name] = EventInfo(event_name=event_name, official_name=official_name)
        if "RoundNumber" in schedule.columns:
            schedule = schedule.sort_values("RoundNumber")
            ordered = []
            for _, row in schedule.iterrows():
                en = str(row["EventName"])
                ordered.append(events[en])
            return ordered
        return list(events.values())

    def get_session_codes_for_event(self, year: int, event_name: str) -> List[str]:
        """Get available session codes for an event."""
        schedule = self.get_event_schedule(year)
        row = schedule[schedule["EventName"] == event_name]
        if row.empty:
            return []
        row = row.iloc[0]

        codes: List[str] = []
        session_cols = [c for c in schedule.columns if c.startswith("Session") and not c.endswith(("Date", "DateUtc"))]
        session_names = {str(row.get(c, "")) for c in session_cols}
        for sched_label, code in SESSION_CODE_MAP:
            if sched_label in session_names and code not in codes:
                codes.append(code)

        if not codes:
            for code in ["FP1", "FP2", "FP3", "Q", "R", "S", "SQ"]:
                try:
                    fastf1.get_session(year, event_name, code)
                    codes.append(code)
                except Exception:
                    pass
        return codes

    def load_session(self, year: int, event_name: str, session_code: str):
        """Load a FastF1 session."""
        session = fastf1.get_session(year, event_name, session_code)
        session.load()
        return session

    @staticmethod
    def format_duration(td) -> str:
        """Format timedelta to mm:ss.sss format."""
        if td is None:
            return "N/A"
        try:
            total_seconds = float(td.total_seconds())
        except Exception:
            return str(td)
        minutes = int(total_seconds // 60)
        seconds = total_seconds - minutes * 60
        return f"{minutes}:{seconds:06.3f}"

    @staticmethod
    def safe_float(value) -> Optional[float]:
        """Safely convert value to non-negative float or None."""
        try:
            if value is None:
                return None
            x = float(value)
            if x < 0:
                return None
            return x
        except Exception:
            return None

