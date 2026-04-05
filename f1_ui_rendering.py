"""Chart and track map rendering methods for F1 analytics UI."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple
import numpy as np
import matplotlib.patches as mpatches
from matplotlib.figure import Figure
from matplotlib.colors import LinearSegmentedColormap

from f1_analytics import (
    compute_consistency_series,
    compute_race_or_quali_telemetry,
    get_driver_name,
)


class UIRenderer:
    """Handles all chart and map rendering."""

    def __init__(self, parent):
        self.parent = parent

    def _clear_plot(self, figure) -> None:
        """Clear figure and reset layout engine."""
        figure.clf()
        try:
            figure.set_layout_engine("constrained")
        except Exception:
            pass

    def _finish_chart_draw(self, canvas, scroll) -> None:
        """Finalize chart drawing."""
        canvas.draw_idle()
        self.parent.update_idletasks()
        if scroll is not None:
            scroll.configure(scrollregion=scroll.bbox("all"))

    def _finish_map_draw(self, canvas) -> None:
        """Finalize map drawing."""
        canvas.draw_idle()
        self.parent.update_idletasks()

    def render_track_map(
        self, session, driver_code: str, figure: Figure, canvas
    ) -> None:
        """Render track map with fastest lap path and detected corners."""
        figure.clf()
        ax = figure.add_subplot(1, 1, 1)
        self.parent.track_axes = ax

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
            elif {"Longitude", "Latitude"}.issubset(telemetry.columns):
                x = telemetry["Longitude"].to_numpy(dtype=float)
                y = telemetry["Latitude"].to_numpy(dtype=float)
            else:
                raise ValueError("Telemetry does not contain track coordinates.")

            speed = (
                telemetry["Speed"].to_numpy(dtype=float)
                if "Speed" in telemetry.columns
                else None
            )
            ax.plot(x, y, color="#444444", linewidth=1.0, alpha=0.7)
            if speed is not None and len(speed) == len(x):
                # Create red-to-green colormap (red=slow, green=fast)
                cmap = LinearSegmentedColormap.from_list(
                    "speed_gradient",
                    ["#ff0000", "#ffff00", "#00ff00"],  # red, yellow, green
                )
                scatter = ax.scatter(x, y, c=speed, cmap=cmap, s=6, edgecolors="none")
                cbar = figure.colorbar(
                    scatter,
                    ax=ax,
                    orientation="horizontal",
                    pad=0.08,
                    label="Speed (km/h)",
                )

            ax.set_title("Track map: fastest lap path")
            ax.set_xlabel("")
            ax.set_ylabel("")
            ax.set_xticks([])
            ax.set_yticks([])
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


    def render_all_charts(
        self,
        quali_session,
        race_session,
        driver_code: str,
        teammate_code: Optional[str],
        tire_stints: List[Tuple[int, int, str]],
    ) -> None:
        """Render all analysis charts (quali speed, race speed/brake/consistency/tires)."""
        self._clear_plot(self.parent.charts_figure)
        gs = self.parent.charts_figure.add_gridspec(
            5, 1, height_ratios=[2.0, 2.0, 1.0, 1.8, 1.0], hspace=0.45
        )

        # Get driver names
        driver_name = get_driver_name(quali_session, driver_code)
        race_driver_name = get_driver_name(race_session, driver_code)

        # Render qualifying speed
        ax_quali = self.parent.charts_figure.add_subplot(gs[0, 0])
        self._render_quali_speed(
            quali_session, driver_code, driver_name, ax_quali
        )

        # Render race speed
        ax_race_speed = self.parent.charts_figure.add_subplot(gs[1, 0])
        self._render_race_speed(race_session, driver_code, race_driver_name, ax_race_speed)

        # Render race brake
        ax_brake = self.parent.charts_figure.add_subplot(gs[2, 0])
        self._render_race_brake(race_session, driver_code, race_driver_name, ax_brake)

        # Render consistency
        ax_cons = self.parent.charts_figure.add_subplot(gs[3, 0])
        self._render_consistency(race_session, driver_code, teammate_code, ax_cons)

        # Render tire stints
        ax_tire = self.parent.charts_figure.add_subplot(gs[4, 0])
        self._render_tire_stints(ax_tire, tire_stints)

        self._finish_chart_draw(
            self.parent.charts_canvas, self.parent.charts_canvas_widget
        )

    def _render_quali_speed(self, quali_session, driver_code: str, driver_name: str, ax) -> None:
        """Render qualifying speed trace."""
        from f1_analytics import compute_qualifying_benchmarks
        
        pole_time, pole_driver_code = compute_qualifying_benchmarks(quali_session)
        pole_name = (
            get_driver_name(quali_session, pole_driver_code)
            if pole_driver_code
            else "N/A"
        )

        traces_quali = compute_race_or_quali_telemetry(
            quali_session, driver_code, include_brake=False
        )
        ax.plot(
            traces_quali.distance_driver,
            traces_quali.speed_driver,
            label=f"{driver_name} (selected driver)",
        )
        ax.plot(
            traces_quali.distance_ref,
            traces_quali.speed_ref,
            label=f"{pole_name} (pole reference)",
            alpha=0.8,
        )
        ax.set_ylabel("Speed (km/h)")
        ax.set_title("Qualifying: driver best lap vs pole reference")
        ax.grid(True, alpha=0.2)
        ax.legend(loc="best")

    def _render_race_speed(self, race_session, driver_code: str, race_driver_name: str, ax) -> None:
        """Render race speed trace."""
        ref_lap = race_session.laps.pick_fastest()
        ref_driver_code = None
        try:
            if hasattr(ref_lap, "empty") and not ref_lap.empty:
                ref_driver_code = ref_lap["Driver"].iloc[0]
            elif hasattr(ref_lap, "get"):
                ref_driver_code = ref_lap.get("Driver")
        except Exception:
            ref_driver_code = None
        ref_name = (
            get_driver_name(race_session, ref_driver_code)
            if ref_driver_code
            else "N/A"
        )

        traces_race = compute_race_or_quali_telemetry(
            race_session, driver_code, include_brake=True
        )
        ax.plot(
            traces_race.distance_driver,
            traces_race.speed_driver,
            label=f"{race_driver_name} (selected driver)",
        )
        ax.plot(
            traces_race.distance_ref,
            traces_race.speed_ref,
            label=f"{ref_name} (reference best lap)",
            alpha=0.8,
        )
        ax.set_ylabel("Speed (km/h)")
        ax.set_title("Race: driver fastest lap vs reference best lap")
        ax.grid(True, alpha=0.2)
        ax.legend(loc="best")

    def _render_race_brake(self, race_session, driver_code: str, race_driver_name: str, ax) -> None:
        """Render race braking trace."""
        ref_lap = race_session.laps.pick_fastest()
        ref_driver_code = None
        try:
            if hasattr(ref_lap, "empty") and not ref_lap.empty:
                ref_driver_code = ref_lap["Driver"].iloc[0]
            elif hasattr(ref_lap, "get"):
                ref_driver_code = ref_lap.get("Driver")
        except Exception:
            ref_driver_code = None
        ref_name = (
            get_driver_name(race_session, ref_driver_code)
            if ref_driver_code
            else "N/A"
        )

        traces_race = compute_race_or_quali_telemetry(
            race_session, driver_code, include_brake=True
        )
        if traces_race.brake_driver is not None and traces_race.brake_ref is not None:
            ax.plot(
                traces_race.distance_driver,
                traces_race.brake_driver,
                label=f"{race_driver_name} brake",
                alpha=0.9,
            )
            ax.plot(
                traces_race.distance_ref,
                traces_race.brake_ref,
                label=f"{ref_name} brake",
                alpha=0.7,
            )
            ax.set_ylabel("Brake (0/1)")
            ax.grid(True, alpha=0.2)
            ax.legend(loc="best")
        else:
            ax.text(
                0.5,
                0.5,
                "Brake data unavailable",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
            ax.set_axis_off()

    def _render_consistency(
        self, race_session, driver_code: str, teammate_code: Optional[str], ax
    ) -> None:
        """Render lap time consistency chart."""
        try:
            driver_cons = compute_consistency_series(race_session, driver_code)
            if len(driver_cons["lap_numbers"]) > 0:
                ax.plot(
                    driver_cons["lap_numbers"],
                    driver_cons["lap_times_sec"],
                    linewidth=1.5,
                    color="#0066cc",
                )
            else:
                ax.text(
                    0.5,
                    0.5,
                    "No quick laps available",
                    ha="center",
                    va="center",
                    transform=ax.transAxes,
                )

            ax.set_xlabel("Lap number (quick laps)")
            ax.set_ylabel("Lap time (s)")
            ax.set_title("Race Consistency (lap times over quick laps)")
            ax.grid(True, alpha=0.2)
        except Exception as exc:
            ax.text(
                0.5,
                0.5,
                f"Consistency plot error:\n{exc}",
                ha="center",
                va="center",
                transform=ax.transAxes,
                fontsize=9,
            )
            ax.set_axis_off()

    def _render_tire_stints(self, ax, tire_stints: List[Tuple[int, int, str]]) -> None:
        """Render tire stint strategy chart."""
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
            for start, end, comp in tire_stints:
                width = end - start + 1
                comp_key = str(comp).strip().upper()
                color = compound_colors.get(comp_key, "#999999")
                ax.broken_barh(
                    [(start - 0.5, width)], (0.25, 0.5), facecolors=color, edgecolor="black"
                )
                ax.text(
                    start + width / 2 - 0.5,
                    0.5,
                    comp_key,
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="black",
                )
            ax.set_xlabel("Lap number")
            ax.set_xlim(
                min(s[0] for s in tire_stints) - 0.5,
                max(s[1] for s in tire_stints) + 0.5,
            )
            ax.set_yticks([])
            ax.set_title("Race tire strategy")
            ax.grid(axis="x", alpha=0.2)
        else:
            ax.text(
                0.5,
                0.5,
                "Tire data unavailable",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
            ax.set_axis_off()
