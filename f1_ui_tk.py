from __future__ import annotations

import threading
import traceback
from dataclasses import asdict
from typing import Any, Callable, Dict, List, Optional, Tuple

import tkinter as tk
from tkinter import messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
import matplotlib.patches as mpatches

import numpy as np

from f1_analytics import (
    compute_fp_top_speed,
    compute_grid_finish_delta,
    compute_lap_summary,
    compute_teammate_lap_summary,
    compute_qualifying_benchmarks,
    compute_consistency_series,
    compute_race_or_quali_telemetry,
    compute_sector_summary,
    compute_tire_compounds,
    compute_tire_per_lap,
    compute_tire_stints,
    get_driver_name,
    telemetry_for_best_lap,
)
from f1_fastf1_service import EventInfo, FastF1Service


class F1App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("F1 Driver Performance Analytics")
        self.geometry("1200x700")

        self.service = FastF1Service()

        self._events: Dict[str, EventInfo] = {}

        self._selected_event_name: Optional[str] = None
        self._selected_driver: Optional[str] = None
        self._driver_code_by_name: Dict[str, str] = {}

        self.charts_figure = Figure(figsize=(10, 20), dpi=100, layout="constrained")
        self.map_figure = Figure(figsize=(10, 7), dpi=100, layout="constrained")
        self.map_axes = None

        self._build_ui()

        # Default year range: matches "range" choice in plan.
        self._year_list = list(range(2018, 2027))
        self.year_cb["values"] = self._year_list
        # Sensible default; adjust if schedule fetch fails.
        self.year_var.set(2024 if 2024 in self._year_list else self._year_list[-1])
        self._on_year_changed(initial=True)

    def _build_ui(self) -> None:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        root = ttk.Frame(self, padding=10)
        root.grid(row=0, column=0, sticky="nsew")
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)
        root.grid_columnconfigure(1, weight=1)
        root.grid_columnconfigure(2, weight=1)

        controls = ttk.LabelFrame(root, text="Selection", padding=10)
        controls.grid(row=0, column=0, columnspan=3, sticky="ew")

        self.year_var = tk.IntVar(value=2024)
        ttk.Label(controls, text="Year").grid(row=0, column=0, sticky="w")
        self.year_cb = ttk.Combobox(
            controls, textvariable=self.year_var, width=10, state="readonly"
        )
        self.year_cb.grid(row=0, column=1, sticky="w")
        self.year_cb.bind("<<ComboboxSelected>>", lambda _: self._on_year_changed(initial=False))

        ttk.Label(controls, text="Grand Prix").grid(row=0, column=2, sticky="w", padx=(20, 0))
        self.event_var = tk.StringVar()
        self.event_cb = ttk.Combobox(controls, textvariable=self.event_var, width=35, state="readonly")
        self.event_cb.grid(row=0, column=3, sticky="w")
        self.event_cb.bind("<<ComboboxSelected>>", lambda _: self._on_event_changed())

        ttk.Label(controls, text="Driver").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.driver_var = tk.StringVar()
        self.driver_cb = ttk.Combobox(controls, textvariable=self.driver_var, width=35, state="readonly")
        self.driver_cb.grid(row=1, column=1, columnspan=3, sticky="w", pady=(8, 0))

        self.load_btn = ttk.Button(controls, text="Load & Analyze", command=self._on_load_clicked)
        self.load_btn.grid(row=2, column=3, sticky="e", pady=(10, 0))

        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(controls, textvariable=self.status_var).grid(row=2, column=0, columnspan=3, sticky="w")

        content = ttk.Frame(root)
        content.grid(row=1, column=0, columnspan=3, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=0, minsize=280)
        content.grid_columnconfigure(1, weight=2, minsize=520)
        content.grid_columnconfigure(2, weight=1, minsize=420)

        # Left side scrollable info
        left_outer = ttk.Frame(content)
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_outer.grid_rowconfigure(0, weight=1)
        left_outer.grid_columnconfigure(0, weight=1)

        self.left_canvas = tk.Canvas(left_outer, highlightthickness=0, borderwidth=0)
        left_vsb = ttk.Scrollbar(left_outer, orient=tk.VERTICAL, command=self.left_canvas.yview)
        self.left_inner = ttk.Frame(self.left_canvas)
        self.left_win = self.left_canvas.create_window((0, 0), window=self.left_inner, anchor="nw")

        def _on_left_inner_configure(event=None):
            self.left_canvas.configure(scrollregion=self.left_canvas.bbox("all"))

        def _on_left_canvas_configure(event):
            self.left_canvas.itemconfigure(self.left_win, width=event.width)

        self.left_inner.bind("<Configure>", _on_left_inner_configure)
        self.left_canvas.bind("<Configure>", _on_left_canvas_configure)
        self.left_canvas.grid(row=0, column=0, sticky="nsew")
        left_vsb.grid(row=0, column=1, sticky="ns")
        self.left_canvas.configure(yscrollcommand=left_vsb.set)

        self.gp_info_frame = ttk.LabelFrame(self.left_inner, text="Grand Prix Info", padding=10)
        self.gp_info_frame.pack(fill=tk.X, pady=(0, 10))
        self.position_frame = ttk.LabelFrame(self.left_inner, text="Position", padding=10)
        self.position_frame.pack(fill=tk.X, pady=(0, 10))
        self.performance_frame = ttk.LabelFrame(self.left_inner, text="Driver Performance", padding=10)
        self.performance_frame.pack(fill=tk.X, pady=(0, 10))
        self.sectors_frame = ttk.LabelFrame(self.left_inner, text="Sector Times", padding=10)
        self.sectors_frame.pack(fill=tk.X, pady=(0, 10))
        self.teammate_frame = ttk.LabelFrame(self.left_inner, text="Teammate Comparison", padding=10)
        self.teammate_frame.pack(fill=tk.X, pady=(0, 10))

        # Charts panel
        charts_outer = ttk.LabelFrame(content, text="Charts", padding=8)
        charts_outer.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        charts_outer.grid_rowconfigure(0, weight=1)
        charts_outer.grid_columnconfigure(0, weight=1)

        self.charts_canvas_widget = tk.Canvas(charts_outer, highlightthickness=0, borderwidth=0)
        charts_vsb = ttk.Scrollbar(charts_outer, orient=tk.VERTICAL, command=self.charts_canvas_widget.yview)
        self.charts_inner = ttk.Frame(self.charts_canvas_widget)
        self.charts_win = self.charts_canvas_widget.create_window((0, 0), window=self.charts_inner, anchor="nw")

        def _on_charts_inner_configure(event=None):
            self.charts_canvas_widget.configure(scrollregion=self.charts_canvas_widget.bbox("all"))

        def _on_charts_canvas_configure(event):
            self.charts_canvas_widget.itemconfigure(self.charts_win, width=event.width)

        self.charts_inner.bind("<Configure>", _on_charts_inner_configure)
        self.charts_canvas_widget.bind("<Configure>", _on_charts_canvas_configure)
        self.charts_canvas_widget.grid(row=0, column=0, sticky="nsew")
        charts_vsb.grid(row=0, column=1, sticky="ns")
        self.charts_canvas_widget.configure(yscrollcommand=charts_vsb.set)

        self._charts_toolbar_host = ttk.Frame(self.charts_inner)
        self._charts_toolbar_host.pack(side=tk.TOP, fill=tk.X)

        self.charts_canvas = FigureCanvasTkAgg(self.charts_figure, master=self.charts_inner)
        self.charts_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.charts_canvas.get_tk_widget().configure(height=1400)

        self.charts_toolbar = NavigationToolbar2Tk(self.charts_canvas, self._charts_toolbar_host)
        self.charts_toolbar.update()
        self.charts_toolbar.pack(side=tk.TOP, fill=tk.X)

        # Track map panel
        map_outer = ttk.LabelFrame(content, text="Track Map", padding=8)
        map_outer.grid(row=0, column=2, sticky="nsew")
        map_outer.grid_rowconfigure(0, weight=1)
        map_outer.grid_columnconfigure(0, weight=1)
        map_outer.configure(width=420)

        self.map_canvas = FigureCanvasTkAgg(self.map_figure, master=map_outer)
        self.map_canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self.map_canvas.get_tk_widget().configure(width=420, height=700)

    def _set_busy(self, busy: bool, msg: Optional[str] = None) -> None:
        self.load_btn.configure(state=("disabled" if busy else "normal"))
        if msg is not None:
            self.status_var.set(msg)
        elif not busy:
            self.status_var.set("Ready.")
        elif not busy:
            self.status_var.set("Ready.")

    def _run_in_thread(
        self,
        fn: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        def worker():
            try:
                result = fn()
                self.after(0, lambda: on_success(result))
            except Exception as e:
                self.after(0, lambda: on_error(e))

        t = threading.Thread(target=worker, daemon=True)
        t.start()

    def _clear_boxes(self) -> None:
        for frame in (self.gp_info_frame, self.position_frame, self.performance_frame, self.sectors_frame, self.teammate_frame):
            for child in frame.winfo_children():
                child.destroy()

    def _write_row(self, frame: ttk.LabelFrame, row: int, label: str, value: str) -> None:
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w")
        ttk.Label(frame, text=value).grid(row=row, column=1, sticky="w")

    def _format_td(self, td: Any) -> str:
        if td is None:
            return "N/A"
        # FastF1 uses pandas Timedelta; support conversion to seconds.
        try:
            return self.service.format_duration(td)
        except Exception:
            return str(td)

    def _on_year_changed(self, initial: bool) -> None:
        year = int(self.year_var.get())
        if year not in self._year_list:
            return
        self._set_busy(True, f"Loading events for {year}...")
        self._selected_event_name = None

        def task():
            events = self.service.get_events(year)
            return events

        def success(events: List[EventInfo]):
            self._events = {e.event_name: e for e in events}
            # Display official names, keep mapping by event_name.
            display = [e.official_name for e in events]
            self.event_cb["values"] = display
            if display:
                self.event_var.set(display[0])
                self._selected_event_name = events[0].event_name
            else:
                self.event_var.set("")
            self.driver_cb["values"] = []
            self.driver_var.set("")
            self._set_busy(False)
            if not initial:
                self._on_event_changed()

        def error(e: Exception):
            self._set_busy(False, "Ready.")
            messagebox.showerror("Error", f"Failed to load events: {e}")

        self._run_in_thread(task, success, error)

    def _on_event_changed(self) -> None:
        year = int(self.year_var.get())
        if not self.event_var.get():
            return
        # Map display name -> event_name using currently stored events.
        selected_official = self.event_var.get()
        event_name = None
        for en, info in self._events.items():
            if info.official_name == selected_official:
                event_name = en
                break
        if event_name is None:
            return
        self._selected_event_name = event_name

        self._set_busy(True, "Loading driver list...")

        def task():
            session = self.service.load_session(year, event_name, "Q")
            drivers = self._infer_driver_codes(session)
            return drivers

        def success(drivers: List[str]):
            self.driver_cb["values"] = drivers
            if drivers:
                # Default to first for now
                self.driver_var.set(drivers[0])
                self._selected_driver = self._driver_code_by_name.get(drivers[0], drivers[0])
            else:
                self.driver_var.set("")
                self._selected_driver = None
            self._set_busy(False)

        def error(e: Exception):
            self._set_busy(False)
            messagebox.showerror("Error", f"Failed to load drivers: {e}")

        self._run_in_thread(task, success, error)

    def _infer_driver_codes(self, session) -> List[str]:
        # Build dropdown display list as full names, but keep mapping to FastF1 driver codes.
        self._driver_code_by_name = {}
        results = session.results
        if "Abbreviation" not in results.columns:
            return []

        display_col = "FullName" if "FullName" in results.columns else ("BroadcastName" if "BroadcastName" in results.columns else None)
        if display_col is None:
            # Worst-case: show abbreviations.
            for code in results["Abbreviation"].dropna().astype(str).unique():
                self._driver_code_by_name[code] = code
            return sorted(self._driver_code_by_name.keys())

        for _, r in results[[display_col, "Abbreviation"]].iterrows():
            name = r.get(display_col, None)
            code = r.get("Abbreviation", None)
            if name is None or code is None:
                continue
            name_s = str(name)
            code_s = str(code)
            if name_s and code_s:
                self._driver_code_by_name[name_s] = code_s

        return sorted(self._driver_code_by_name.keys())

    def _clear_plot(self, figure) -> None:
        # Only clear the figure. Do not call subplots() here — render methods add their own
        # axes; an extra default subplot caused overlapping axes with multi-panel charts.
        figure.clf()
        try:
            figure.set_layout_engine("constrained")
        except Exception:
            pass

    def _finish_chart_draw(self, canvas, scroll) -> None:
        canvas.draw_idle()
        self.update_idletasks()
        if scroll is not None:
            scroll.configure(scrollregion=scroll.bbox("all"))

    def _finish_map_draw(self, canvas) -> None:
        canvas.draw_idle()
        self.update_idletasks()

    def _render_track_map(self, session, driver_code: str, figure, canvas) -> None:
        figure.clf()
        ax = figure.add_subplot(1, 1, 1)
        self.track_axes = ax

        try:
            laps = session.laps.pick_driver(driver_code)
            if laps is None or len(laps) == 0:
                raise ValueError("No laps available for selected driver.")

            lap = laps.pick_fastest()
            if lap is None:
                raise ValueError("No fastest lap available for selected driver.")

            telemetry = lap.get_telemetry()
            if telemetry is None or telemetry.empty:
                raise ValueError("No telemetry available for the selected lap.")

            if {"X", "Y"}.issubset(telemetry.columns):
                x = telemetry["X"].to_numpy(dtype=float)
                y = telemetry["Y"].to_numpy(dtype=float)
                xlabel = "X (m)"
                ylabel = "Y (m)"
            elif {"Longitude", "Latitude"}.issubset(telemetry.columns):
                x = telemetry["Longitude"].to_numpy(dtype=float)
                y = telemetry["Latitude"].to_numpy(dtype=float)
                xlabel = "Longitude"
                ylabel = "Latitude"
            else:
                raise ValueError("Telemetry does not contain track coordinates.")

            speed = telemetry["Speed"].to_numpy(dtype=float) if "Speed" in telemetry.columns else None
            ax.plot(x, y, color="#444444", linewidth=1.0, alpha=0.7)
            if speed is not None and len(speed) == len(x):
                scatter = ax.scatter(x, y, c=speed, cmap="viridis", s=6, edgecolors="none")
                figure.colorbar(
                    scatter,
                    ax=ax,
                    orientation="horizontal",
                    pad=0.08,
                    label="Speed (km/h)",
                )

            corner_indices = self._detect_track_corners(x, y, speed)
            for idx, corner in enumerate(corner_indices[:8], start=1):
                ax.plot(x[corner], y[corner], marker="o", color="red", markersize=5)
                ax.annotate(
                    f"C{idx}",
                    (x[corner], y[corner]),
                    color="red",
                    fontsize=8,
                    textcoords="offset points",
                    xytext=(6, 6),
                )

            ax.set_title("Track map: fastest lap path with detected corners")
            ax.set_xlabel("")
            ax.set_ylabel("")
            ax.set_aspect("equal", adjustable="box")
            ax.grid(True, alpha=0.2)
        except Exception as exc:
            ax.text(
                0.5,
                0.5,
                f"Track map unavailable:\n{exc}",
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=10,
            )
            ax.set_axis_off()

        self._finish_map_draw(canvas)

    def _detect_track_corners(self, x: np.ndarray, y: np.ndarray, speed: Optional[np.ndarray]) -> list[int]:
        if len(x) < 10:
            return []

        dx = np.diff(x)
        dy = np.diff(y)
        dist = np.hypot(dx, dy)
        valid = dist > 1e-3
        if valid.sum() < 3:
            return []

        dirs = np.zeros((len(dx), 2), dtype=float)
        dirs[valid, 0] = dx[valid] / dist[valid]
        dirs[valid, 1] = dy[valid] / dist[valid]
        dot = np.sum(dirs[:-1] * dirs[1:], axis=1)
        dot = np.clip(dot, -1.0, 1.0)
        angles = np.arccos(dot)
        arc_length = (dist[:-1] + dist[1:]) / 2.0
        curvature = angles / np.maximum(arc_length, 1e-3)

        if len(curvature) < 3:
            return []

        smooth = np.convolve(curvature, np.ones(5) / 5.0, mode="same")
        threshold = np.nanpercentile(smooth, 90) if len(smooth) >= 5 else np.nanmax(smooth)
        peaks = [i + 1 for i in range(1, len(smooth) - 1) if smooth[i] > smooth[i - 1] and smooth[i] > smooth[i + 1] and smooth[i] >= threshold]

        if speed is not None and len(peaks) > 0:
            speed_vals = np.asarray(speed, dtype=float)
            slow_threshold = np.nanpercentile(speed_vals, 30)
            peaks = [i for i in peaks if speed_vals[i] <= slow_threshold]

        if not peaks:
            peaks = sorted(range(len(curvature)), key=lambda i: curvature[i], reverse=True)[:8]
            peaks = [int(i + 1) for i in peaks]

        return peaks[:8]

    def _render_speed_brake(self, traces, title: str, figure, canvas, scroll) -> None:
        self._clear_plot(figure)
        gs = figure.add_gridspec(2, 1, height_ratios=[2, 1], hspace=0.4)
        ax_speed = figure.add_subplot(gs[0, 0])
        ax_brake = figure.add_subplot(gs[1, 0])

        # Speed traces
        ax_speed.plot(traces.distance_driver, traces.speed_driver, label="Selected driver")
        ax_speed.plot(traces.distance_ref, traces.speed_ref, label="Reference best lap (any driver)", alpha=0.8)
        ax_speed.set_ylabel("Speed (km/h)")
        ax_speed.set_title(title)
        ax_speed.grid(True, alpha=0.2)
        ax_speed.legend(loc="best")

        if traces.brake_driver is not None and traces.brake_ref is not None:
            ax_brake.plot(traces.distance_driver, traces.brake_driver, label="Selected driver braking", alpha=0.9)
            ax_brake.plot(traces.distance_ref, traces.brake_ref, label="Reference best lap braking", alpha=0.7)
            ax_brake.set_ylabel("Brake (0/1)")
            ax_brake.set_xlabel("Distance (m)")
            ax_brake.grid(True, alpha=0.2)
            ax_brake.legend(loc="best")

        self._finish_chart_draw(canvas, scroll)

    def _render_speed(self, traces, title: str, driver_label: str, ref_label: str, figure, canvas, scroll) -> None:
        self._clear_plot(figure)
        ax = figure.add_subplot(1, 1, 1)
        self.axes = ax
        ax.plot(traces.distance_driver, traces.speed_driver, label=driver_label)
        ax.plot(traces.distance_ref, traces.speed_ref, label=ref_label, alpha=0.8)
        ax.set_ylabel("Speed (km/h)")
        ax.set_xlabel("Distance (m)")
        ax.set_title(title)
        ax.grid(True, alpha=0.2)
        ax.legend(loc="best")
        self._finish_chart_draw(canvas, scroll)

    def _render_race_speed_brake_and_consistency(
        self,
        session,
        driver_code: str,
        teammate_code: Optional[str],
        traces,
        title: str,
        driver_label: str,
        ref_label: str,
        figure,
        canvas,
        scroll,
        tire_stints: List[Tuple[int, int, str]],
    ) -> None:
        # Speed + braking (top), lap-time consistency, tire compounds.
        self._clear_plot(figure)
        gs = figure.add_gridspec(4, 1, height_ratios=[2.4, 1.0, 1.8, 1.0], hspace=0.45)

        ax_speed = figure.add_subplot(gs[0, 0])
        ax_brake = figure.add_subplot(gs[1, 0])
        ax_cons = figure.add_subplot(gs[2, 0])
        ax_tire = figure.add_subplot(gs[3, 0])

        ax_speed.plot(traces.distance_driver, traces.speed_driver, label=driver_label)
        ax_speed.plot(traces.distance_ref, traces.speed_ref, label=ref_label, alpha=0.8)
        ax_speed.set_ylabel("Speed (km/h)")
        ax_speed.set_title(title)
        ax_speed.grid(True, alpha=0.2)
        ax_speed.legend(loc="best")

        if traces.brake_driver is not None and traces.brake_ref is not None:
            ax_brake.plot(traces.distance_driver, traces.brake_driver, label=f"{driver_label} brake", alpha=0.9)
            ax_brake.plot(traces.distance_ref, traces.brake_ref, label=f"{ref_label} brake", alpha=0.7)
            ax_brake.set_ylabel("Brake (0/1)")
            ax_brake.grid(True, alpha=0.2)
            ax_brake.legend(loc="best")
        else:
            ax_brake.text(
                0.5,
                0.5,
                "Brake data unavailable",
                ha="center",
                va="center",
                transform=ax_brake.transAxes,
            )
            ax_brake.set_axis_off()

        # Consistency plot: LapTime vs LapNumber for quick laps.
        try:
            driver_cons = compute_consistency_series(session, driver_code)
            if len(driver_cons["lap_numbers"]) > 0:
                ax_cons.plot(
                    driver_cons["lap_numbers"],
                    driver_cons["lap_times_sec"],
                    label="Driver",
                    linewidth=1.5,
                )
            else:
                ax_cons.text(
                    0.5,
                    0.5,
                    "No quick laps available",
                    ha="center",
                    va="center",
                    transform=ax_cons.transAxes,
                )

            if teammate_code:
                mate_cons = compute_consistency_series(session, teammate_code)
                if len(mate_cons["lap_numbers"]) > 0:
                    ax_cons.plot(
                        mate_cons["lap_numbers"],
                        mate_cons["lap_times_sec"],
                        label=f"Teammate {teammate_code}",
                        alpha=0.9,
                        linewidth=1.2,
                    )

            ax_cons.set_xlabel("Lap number (quick laps)")
            ax_cons.set_ylabel("Lap time (s)")
            ax_cons.set_title("Consistency (lap times over quick laps)")
            ax_cons.grid(True, alpha=0.2)
            handles, labels = ax_cons.get_legend_handles_labels()
            if handles:
                ax_cons.legend(loc="best")
        except Exception as exc:
            ax_cons.text(
                0.5,
                0.5,
                f"Consistency plot error:\n{exc}",
                ha="center",
                va="center",
                transform=ax_cons.transAxes,
                fontsize=9,
            )
            ax_cons.set_axis_off()

        # Tire stints
        if tire_stints:
            for start, end, comp in tire_stints:
                width = end - start + 1
                ax_tire.bar(start, 1, width=width, align='edge', color='skyblue', alpha=0.7)
                ax_tire.text(start + width/2, 0.5, f"{start}-{end} {comp}", ha='center', va='center', fontsize=8)
            ax_tire.set_xlabel("Lap number")
            ax_tire.set_ylabel("Tire compound")
            ax_tire.set_title("Tire stints")
            ax_tire.set_yticks([])
            min_lap = min(s[0] for s in tire_stints)
            max_lap = max(s[1] for s in tire_stints)
            ax_tire.set_xlim(min_lap-0.5, max_lap+0.5)
        else:
            ax_tire.text(
                0.5,
                0.5,
                "Tire data unavailable",
                ha="center",
                va="center",
                transform=ax_tire.transAxes,
            )
            ax_tire.set_axis_off()

        self._finish_chart_draw(canvas, scroll)

    def _on_load_clicked(self) -> None:
        year = int(self.year_var.get())
        event_name = self._selected_event_name
        driver_display = self.driver_var.get() if self.driver_var.get() else None
        driver_code = None
        if driver_display:
            driver_code = self._driver_code_by_name.get(driver_display, driver_display)

        if not event_name or not driver_code:
            messagebox.showwarning("Missing input", "Please select year, Grand Prix, and driver.")
            return

        self._set_busy(True, "Loading session data + computing analytics...")

        def task():
            quali_session = self.service.load_session(year, event_name, "Q")
            race_session = self.service.load_session(year, event_name, "R")
            return quali_session, race_session

        def success(sessions):
            quali_session, race_session = sessions
            try:
                self._clear_boxes()
                self._render_sessions(quali_session, race_session, year, event_name, driver_code)
                self._set_busy(False)
            except Exception as e:
                self._set_busy(False, "Ready.")
                messagebox.showerror("Error", f"Failed to analyze sessions: {e}\n\n{traceback.format_exc()}")

        def error(e: Exception):
            self._set_busy(False)
            messagebox.showerror("Error", f"Failed to load sessions: {e}")

        self._run_in_thread(task, success, error)

    def _render_qualifying_session(self, session, year: int, event_name: str, driver_code: str) -> None:
        # GP Info
        self._write_row(self.gp_info_frame, 0, "Year", str(year))
        self._write_row(self.gp_info_frame, 1, "Event", str(event_name))
        self._write_row(self.gp_info_frame, 2, "Session", "Qualifying")
        self._write_row(self.gp_info_frame, 3, "Driver", str(driver_code))

        summary = compute_lap_summary(session, driver_code)
        pole_time, pole_driver = compute_qualifying_benchmarks(session)
        sectors = compute_sector_summary(session, driver_code)
        teammate_code, teammate_summary = None, None
        try:
            teammate_code, teammate_summary = compute_teammate_lap_summary(session, driver_code)
        except Exception:
            teammate_code, teammate_summary = None, None

        # Position: pole info
        self._write_row(self.position_frame, 0, "Pole time", self._format_td(pole_time))
        self._write_row(self.position_frame, 1, "Pole driver", str(pole_driver) if pole_driver is not None else "N/A")
        delta = None
        if summary.best_lap_time is not None and pole_time is not None:
            try:
                delta = summary.best_lap_time - pole_time
            except Exception:
                delta = None
        self._write_row(self.position_frame, 2, "Delta to pole", self._format_td(delta))

        # Performance
        self._write_row(self.performance_frame, 0, "Best lap time", self._format_td(summary.best_lap_time))
        self._write_row(self.performance_frame, 1, "Avg quick lap time", self._format_td(summary.avg_quick_lap_time))
        self._write_row(self.performance_frame, 2, "Consistency (std dev)", self._format_td(summary.consistency_std))

        # Sectors
        self._write_row(self.sectors_frame, 0, "Sector 1 (driver)", self._format_td(sectors.sector1_time))
        self._write_row(self.sectors_frame, 1, "Sector 1 (best)", self._format_td(sectors.best_sector1_time))
        self._write_row(self.sectors_frame, 2, "Sector 2 (driver)", self._format_td(sectors.sector2_time))
        self._write_row(self.sectors_frame, 3, "Sector 2 (best)", self._format_td(sectors.best_sector2_time))
        self._write_row(self.sectors_frame, 4, "Sector 3 (driver)", self._format_td(sectors.sector3_time))
        self._write_row(self.sectors_frame, 5, "Sector 3 (best)", self._format_td(sectors.best_sector3_time))

        # Teammate
        self._write_row(self.teammate_frame, 0, "Teammate", str(teammate_code) if teammate_code else "N/A")
        if teammate_summary is not None:
            self._write_row(self.teammate_frame, 1, "Teammate best lap", self._format_td(teammate_summary.best_lap_time))

        # Render quali map
        self._render_track_map(session, driver_code, self.map_figure, self.map_canvas)

    def _render_sessions(self, quali_session, race_session, year: int, event_name: str, driver_code: str) -> None:
        # Use race for info, since it's the main
        # GP Info
        self._write_row(self.gp_info_frame, 0, "Year", str(year))
        self._write_row(self.gp_info_frame, 1, "Event", str(event_name))
        self._write_row(self.gp_info_frame, 2, "Session", "Race")
        self._write_row(self.gp_info_frame, 3, "Driver", str(driver_code))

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
        self._write_row(self.position_frame, 0, "Grid position", str(int(grid)) if grid is not None else "N/A")
        self._write_row(self.position_frame, 1, "Finish position", str(int(finish)) if finish is not None else "N/A")
        delta = None
        if grid is not None and finish is not None:
            delta = grid - finish  # Positive: gained positions, Negative: lost
        self._write_row(self.position_frame, 2, "Position delta", f"{delta:+.0f}" if delta is not None else "N/A")

        # Performance
        self._write_row(self.performance_frame, 0, "Best lap time", self._format_td(summary.best_lap_time))
        self._write_row(self.performance_frame, 1, "Avg quick lap time", self._format_td(summary.avg_quick_lap_time))
        self._write_row(self.performance_frame, 2, "Consistency (std dev)", self._format_td(summary.consistency_std))
        self._write_row(self.performance_frame, 3, "Tire compounds", ", ".join(tire_compounds) if tire_compounds else "N/A")

        # Sectors
        self._write_row(self.sectors_frame, 0, "Sector 1 (driver)", self._format_td(sectors.sector1_time))
        self._write_row(self.sectors_frame, 1, "Sector 1 (best)", self._format_td(sectors.best_sector1_time))
        self._write_row(self.sectors_frame, 2, "Sector 2 (driver)", self._format_td(sectors.sector2_time))
        self._write_row(self.sectors_frame, 3, "Sector 2 (best)", self._format_td(sectors.best_sector2_time))
        self._write_row(self.sectors_frame, 4, "Sector 3 (driver)", self._format_td(sectors.sector3_time))
        self._write_row(self.sectors_frame, 5, "Sector 3 (best)", self._format_td(sectors.best_sector3_time))

        # Teammate
        self._write_row(self.teammate_frame, 0, "Teammate", str(teammate_code) if teammate_code else "N/A")
        if teammate_summary is not None:
            self._write_row(self.teammate_frame, 1, "Teammate best lap", self._format_td(teammate_summary.best_lap_time))

        # Render all charts
        self._render_all_charts(quali_session, race_session, driver_code, teammate_code, tire_stints)

        # Render race map
        self._render_track_map(race_session, driver_code, self.map_figure, self.map_canvas)

    def _render_all_charts(self, quali_session, race_session, driver_code: str, teammate_code: Optional[str], tire_stints: List[Tuple[int, int, str]]) -> None:
        self._clear_plot(self.charts_figure)
        gs = self.charts_figure.add_gridspec(5, 1, height_ratios=[2.0, 2.0, 1.0, 1.8, 1.0], hspace=0.45)

        # Get driver names
        driver_name = get_driver_name(quali_session, driver_code)
        pole_time, pole_driver_code = compute_qualifying_benchmarks(quali_session)
        pole_name = get_driver_name(quali_session, pole_driver_code) if pole_driver_code else "N/A"

        race_driver_name = get_driver_name(race_session, driver_code)
        ref_lap = race_session.laps.pick_fastest()
        ref_driver_code = None
        try:
            if hasattr(ref_lap, "empty") and not ref_lap.empty:
                ref_driver_code = ref_lap["Driver"].iloc[0]
            elif hasattr(ref_lap, "get"):
                ref_driver_code = ref_lap.get("Driver")
        except Exception:
            ref_driver_code = None
        ref_name = get_driver_name(race_session, ref_driver_code) if ref_driver_code else "N/A"

        # Qualifying speed
        ax_quali = self.charts_figure.add_subplot(gs[0, 0])
        traces_quali = compute_race_or_quali_telemetry(quali_session, driver_code, include_brake=False)
        ax_quali.plot(traces_quali.distance_driver, traces_quali.speed_driver, label=f"{driver_name} (selected driver)")
        ax_quali.plot(traces_quali.distance_ref, traces_quali.speed_ref, label=f"{pole_name} (pole reference)", alpha=0.8)
        ax_quali.set_ylabel("Speed (km/h)")
        ax_quali.set_title("Qualifying: driver best lap vs pole reference")
        ax_quali.grid(True, alpha=0.2)
        ax_quali.legend(loc="best")

        # Race speed
        ax_race_speed = self.charts_figure.add_subplot(gs[1, 0])
        traces_race = compute_race_or_quali_telemetry(race_session, driver_code, include_brake=True)
        ax_race_speed.plot(traces_race.distance_driver, traces_race.speed_driver, label=f"{race_driver_name} (selected driver)")
        ax_race_speed.plot(traces_race.distance_ref, traces_race.speed_ref, label=f"{ref_name} (reference best lap)", alpha=0.8)
        ax_race_speed.set_ylabel("Speed (km/h)")
        ax_race_speed.set_title("Race: driver fastest lap vs reference best lap")
        ax_race_speed.grid(True, alpha=0.2)
        ax_race_speed.legend(loc="best")

        # Race brake
        ax_brake = self.charts_figure.add_subplot(gs[2, 0])
        if traces_race.brake_driver is not None and traces_race.brake_ref is not None:
            ax_brake.plot(traces_race.distance_driver, traces_race.brake_driver, label=f"{race_driver_name} brake", alpha=0.9)
            ax_brake.plot(traces_race.distance_ref, traces_race.brake_ref, label=f"{ref_name} brake", alpha=0.7)
            ax_brake.set_ylabel("Brake (0/1)")
            ax_brake.grid(True, alpha=0.2)
            ax_brake.legend(loc="best")
        else:
            ax_brake.text(0.5, 0.5, "Brake data unavailable", ha="center", va="center", transform=ax_brake.transAxes)
            ax_brake.set_axis_off()

        # Consistency
        ax_cons = self.charts_figure.add_subplot(gs[3, 0])
        try:
            driver_cons = compute_consistency_series(race_session, driver_code)
            if len(driver_cons["lap_numbers"]) > 0:
                ax_cons.plot(driver_cons["lap_numbers"], driver_cons["lap_times_sec"], label="Driver", linewidth=1.5)
            else:
                ax_cons.text(0.5, 0.5, "No quick laps available", ha="center", va="center", transform=ax_cons.transAxes)

            if teammate_code:
                mate_cons = compute_consistency_series(race_session, teammate_code)
                if len(mate_cons["lap_numbers"]) > 0:
                    ax_cons.plot(mate_cons["lap_numbers"], mate_cons["lap_times_sec"], label=f"Teammate {teammate_code}", alpha=0.9, linewidth=1.2)

            ax_cons.set_xlabel("Lap number (quick laps)")
            ax_cons.set_ylabel("Lap time (s)")
            ax_cons.set_title("Race Consistency (lap times over quick laps)")
            ax_cons.grid(True, alpha=0.2)
            handles, labels = ax_cons.get_legend_handles_labels()
            if handles:
                ax_cons.legend(loc="best")
        except Exception as exc:
            ax_cons.text(0.5, 0.5, f"Consistency plot error:\n{exc}", ha="center", va="center", transform=ax_cons.transAxes, fontsize=9)
            ax_cons.set_axis_off()

        # Tire stints
        ax_tire = self.charts_figure.add_subplot(gs[4, 0])
        if tire_stints:
            compound_colors = {
                "SOFT": "#c10000",
                "MEDIUM": "#ffc000",
                "HARD": "#7f7f7f",
                "INTERMEDIATE": "#00a050",
                "WET": "#0066cc",
                "EXTREME WET": "#004488",
                "SUPERSOFT": "#ff4f4f",
                "SUPER SOFT": "#ff4f4f",
                "HYPERSOFT": "#ff99ff",
                "ULTRASOFT": "#ff66cc",
            }
            plotted = []
            bars = []
            for start, end, comp in tire_stints:
                width = end - start + 1
                comp_key = str(comp).strip().upper()
                color = compound_colors.get(comp_key, "#999999")
                ax_tire.broken_barh([(start - 0.5, width)], (0.25, 0.5), facecolors=color, edgecolor="black")
                ax_tire.text(start + width / 2 - 0.5, 0.5, comp_key, ha="center", va="center", fontsize=8, color="black")
                if comp_key not in plotted:
                    plotted.append(comp_key)
                    bars.append(mpatches.Patch(color=color, label=comp_key))
            ax_tire.set_xlabel("Lap number")
            ax_tire.set_xlim(min(s[0] for s in tire_stints) - 0.5, max(s[1] for s in tire_stints) + 0.5)
            ax_tire.set_yticks([])
            ax_tire.set_title("Race tire strategy")
            ax_tire.grid(axis="x", alpha=0.2)
        else:
            ax_tire.text(0.5, 0.5, "Tire data unavailable", ha="center", va="center", transform=ax_tire.transAxes)
            ax_tire.set_axis_off()

        self._finish_chart_draw(self.charts_canvas, self.charts_canvas_widget)

def run_app() -> None:
    app = F1App()
    app.mainloop()

