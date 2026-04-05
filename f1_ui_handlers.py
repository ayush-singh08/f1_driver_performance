"""Event handlers and session data loading for F1 analytics UI."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import threading
import traceback
from tkinter import messagebox

from f1_fastf1_service import FastF1Service
from f1_analytics import (
    compute_lap_summary,
    compute_teammate_lap_summary,
    compute_qualifying_benchmarks,
    compute_sector_summary,
    compute_tire_compounds,
    compute_tire_stints,
    compute_grid_finish_delta,
)


class UIHandlers:
    """Handles user interaction events and async data loading."""

    def __init__(self, parent):
        self.parent = parent
        self.service = FastF1Service()

    def on_load_clicked(self) -> None:
        """Load sessions and populate UI with analysis."""
        year = int(self.parent.year_var.get())
        event_name = self.parent.event_var.get()
        driver_display = self.parent.driver_var.get()

        if not event_name or not driver_display:
            messagebox.showwarning("Missing input", "Please select year, Grand Prix, and driver.")
            return

        # Map display name to driver code
        driver_code = self.parent._driver_code_by_name.get(driver_display, driver_display)

        self.parent._set_busy(True, "Loading session data + computing analytics...")

        def task():
            quali_session = self.service.load_session(year, event_name, "Q")
            race_session = self.service.load_session(year, event_name, "R")
            return quali_session, race_session

        def success(sessions):
            quali_session, race_session = sessions
            try:
                self.parent.quali_session = quali_session
                self.parent.race_session = race_session
                self.parent.utils.clear_boxes()
                self._render_sessions(quali_session, race_session, year, event_name, driver_code)
                self.parent._set_busy(False)
            except Exception as e:
                self.parent._set_busy(False, "Ready.")
                messagebox.showerror("Error", f"Failed to analyze sessions: {e}\n\n{traceback.format_exc()}")

        def error(e: Exception):
            self.parent._set_busy(False)
            messagebox.showerror("Error", f"Failed to load sessions: {e}")

        self.parent._run_in_thread(task, success, error)

    def on_year_changed(self) -> None:
        """Update events dropdown when year changes."""
        year = int(self.parent.year_var.get())

        self.parent._set_busy(True, f"Loading events for {year}...")
        self.parent._selected_event_name = None

        def task():
            events = self.service.get_events(year)
            return events

        def success(events):
            self.parent._events = {e.event_name: e for e in events}
            display = [e.official_name for e in events]
            self.parent.event_combo["values"] = display
            if display:
                self.parent.event_var.set(display[0])
                self.parent._selected_event_name = events[0].event_name
            else:
                self.parent.event_var.set("")
            self.parent.driver_combo["values"] = []
            self.parent.driver_var.set("")
            self.parent._set_busy(False)
            self.on_event_changed()

        def error(e: Exception):
            self.parent._set_busy(False, "Ready.")
            messagebox.showerror("Error", f"Failed to load events: {e}")

        self.parent._run_in_thread(task, success, error)

    def on_event_changed(self) -> None:
        """Update driver list when event changes."""
        year = int(self.parent.year_var.get())
        if not self.parent.event_var.get():
            return

        selected_official = self.parent.event_var.get()
        event_name = None
        for en, info in self.parent._events.items():
            if info.official_name == selected_official:
                event_name = en
                break
        if event_name is None:
            return
        self.parent._selected_event_name = event_name

        self.parent._set_busy(True, "Loading driver list...")

        def task():
            session = self.service.load_session(year, event_name, "Q")
            drivers = self._infer_driver_codes(session)
            return drivers

        def success(drivers: List[str]):
            self.parent.driver_combo["values"] = drivers
            if drivers:
                self.parent.driver_var.set(drivers[0])
            else:
                self.parent.driver_var.set("")
            self.parent._set_busy(False)

        def error(e: Exception):
            self.parent._set_busy(False)
            messagebox.showerror("Error", f"Failed to load drivers: {e}")

        self.parent._run_in_thread(task, success, error)

    def _infer_driver_codes(self, session) -> List[str]:
        """Extract driver codes and full names from session."""
        self.parent._driver_code_by_name = {}
        results = session.results
        if "Abbreviation" not in results.columns:
            return []

        display_col = (
            "FullName"
            if "FullName" in results.columns
            else ("BroadcastName" if "BroadcastName" in results.columns else None)
        )
        if display_col is None:
            for code in results["Abbreviation"].dropna().astype(str).unique():
                self.parent._driver_code_by_name[code] = code
            return sorted(self.parent._driver_code_by_name.keys())

        for _, r in results[[display_col, "Abbreviation"]].iterrows():
            name = r.get(display_col, None)
            code = r.get("Abbreviation", None)
            if name is None or code is None:
                continue
            name_s = str(name)
            code_s = str(code)
            if name_s and code_s:
                self.parent._driver_code_by_name[name_s] = code_s

        return sorted(self.parent._driver_code_by_name.keys())

    def _render_sessions(self, quali_session, race_session, year: int, event_name: str, driver_code: str) -> None:
        """Render all analysis data to info boxes and charts."""
        # GP Info
        self.parent.utils.write_row(self.parent.gp_info_frame, "Year", str(year))
        self.parent.utils.write_row(self.parent.gp_info_frame, "Event", str(event_name))
        self.parent.utils.write_row(self.parent.gp_info_frame, "Session", "Race")
        self.parent.utils.write_row(self.parent.gp_info_frame, "Driver", str(driver_code))

        grid, finish = compute_grid_finish_delta(race_session, driver_code)
        summary = compute_lap_summary(race_session, driver_code)
        sectors = compute_sector_summary(race_session, driver_code)
        teammate_code, teammate_summary = None, None
        try:
            teammate_code, teammate_summary = compute_teammate_lap_summary(race_session, driver_code)
        except Exception:
            teammate_code, teammate_summary = None, None
        tire_compounds = compute_tire_compounds(race_session, driver_code)
        tire_stints = compute_tire_stints(race_session, driver_code)

        # Position
        self.parent.utils.write_row(self.parent.position_frame, "Grid position", str(int(grid)) if grid is not None else "N/A")
        self.parent.utils.write_row(self.parent.position_frame, "Finish position", str(int(finish)) if finish is not None else "N/A")
        delta = None
        if grid is not None and finish is not None:
            delta = grid - finish
        self.parent.utils.write_row(self.parent.position_frame, "Position delta", f"{delta:+.0f}" if delta is not None else "N/A")

        # Performance
        self.parent.utils.write_row(self.parent.performance_frame, "Best lap time", self.parent._format_td(summary.best_lap_time))
        self.parent.utils.write_row(self.parent.performance_frame, "Avg quick lap time", self.parent._format_td(summary.avg_quick_lap_time))
        self.parent.utils.write_row(self.parent.performance_frame, "Consistency (std dev)", self.parent._format_td(summary.consistency_std))
        self.parent.utils.write_row(self.parent.performance_frame, "Tire compounds", ", ".join(tire_compounds) if tire_compounds else "N/A")

        # Sectors
        self.parent.utils.write_row(self.parent.sectors_frame, "Sector 1 (driver)", self.parent._format_td(sectors.sector1_time))
        self.parent.utils.write_row(self.parent.sectors_frame, "Sector 1 (best)", self.parent._format_td(sectors.best_sector1_time))
        self.parent.utils.write_row(self.parent.sectors_frame, "Sector 2 (driver)", self.parent._format_td(sectors.sector2_time))
        self.parent.utils.write_row(self.parent.sectors_frame, "Sector 2 (best)", self.parent._format_td(sectors.best_sector2_time))
        self.parent.utils.write_row(self.parent.sectors_frame, "Sector 3 (driver)", self.parent._format_td(sectors.sector3_time))
        self.parent.utils.write_row(self.parent.sectors_frame, "Sector 3 (best)", self.parent._format_td(sectors.best_sector3_time))

        # Teammate
        self.parent.utils.write_row(self.parent.teammate_frame, "Teammate", str(teammate_code) if teammate_code else "N/A")
        if teammate_summary is not None:
            self.parent.utils.write_row(self.parent.teammate_frame, "Teammate best lap", self.parent._format_td(teammate_summary.best_lap_time))

        # Render all charts and track map
        self.parent.renderer.render_all_charts(
            quali_session, race_session, driver_code, teammate_code, tire_stints
        )
        self.parent.renderer.render_track_map(
            race_session, driver_code, self.parent.map_figure, self.parent.map_canvas
        )

        self.parent.status_var.set("Ready.")
