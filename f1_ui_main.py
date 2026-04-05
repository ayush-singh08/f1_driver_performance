"""Main F1 Analytics application class."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional
import threading
import tkinter as tk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure

from f1_ui_layout import UILayout
from f1_ui_handlers import UIHandlers
from f1_ui_rendering import UIRenderer
from f1_ui_utils import UIUtils
from f1_fastf1_service import EventInfo, FastF1Service


class F1App(tk.Tk):
    """Main F1 Driver Performance Analytics application."""

    def __init__(self) -> None:
        super().__init__()
        self.title("F1 Driver Performance Analytics")
        self.geometry("1200x700")

        # Service layer
        self.service = FastF1Service()

        # Session data
        self.quali_session = None
        self.race_session = None

        # Event and driver mappings
        self._events: Dict[str, EventInfo] = {}
        self._selected_event_name: Optional[str] = None
        self._driver_code_by_name: Dict[str, str] = {}

        # Matplotlib figures
        self.charts_figure = Figure(figsize=(10, 20), dpi=100, layout="constrained")
        self.map_figure = Figure(figsize=(10, 7), dpi=100, layout="constrained")
        self.map_axes = None
        self.track_axes = None

        # Initialize UI modules
        self.layout = UILayout(self)
        self.handlers = UIHandlers(self)
        self.renderer = UIRenderer(self)
        self.utils = UIUtils(self)

        # Build UI
        self.layout.build_ui()

        # Populate year dropdown
        self._year_list = list(range(2018, 2027))
        self.year_cb["values"] = self._year_list
        self.year_var.set(2024 if 2024 in self._year_list else self._year_list[-1])
        self.handlers.on_year_changed()

    def _set_busy(self, busy: bool, msg: Optional[str] = None) -> None:
        """Set UI busy state and optional status message."""
        self.load_btn.configure(state=("disabled" if busy else "normal"))
        if msg is not None:
            self.status_var.set(msg)
        elif not busy:
            self.status_var.set("Ready.")

    def _run_in_thread(
        self,
        fn: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_error: Callable[[Exception], None],
    ) -> None:
        """Run a function in background thread and call callbacks on completion."""
        def worker():
            try:
                result = fn()
                self.after(0, lambda: on_success(result))
            except Exception as e:
                self.after(0, lambda: on_error(e))

        t = threading.Thread(target=worker, daemon=True)
        t.start()

    def _format_td(self, td: Any) -> str:
        """Format timedelta to string (m:ss.t format) or N/A."""
        if td is None:
            return "N/A"
        try:
            return self.service.format_duration(td)
        except Exception:
            return str(td)


def run_app() -> None:
    """Launch the F1 Analytics application."""
    app = F1App()
    app.mainloop()


if __name__ == "__main__":
    run_app()
