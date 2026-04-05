"""UI layout and widget initialization for F1 analytics."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure


class UILayout:
    """Manages UI structure, frames, and layout."""

    def __init__(self, parent):
        self.parent = parent

    def build_ui(self) -> None:
        """Build complete UI with 3-column layout: left info, center charts, right track map."""
        self.parent.grid_rowconfigure(0, weight=1)
        self.parent.grid_columnconfigure(0, weight=1)

        root = ttk.Frame(self.parent, padding=10)
        root.grid(row=0, column=0, sticky="nsew")
        root.grid_rowconfigure(1, weight=1)
        root.grid_columnconfigure(0, weight=1)
        root.grid_columnconfigure(1, weight=1)
        root.grid_columnconfigure(2, weight=1)

        # Control panel (top)
        self._build_control_panel(root)

        # Content area (bottom) with 3 columns
        content = ttk.Frame(root)
        content.grid(row=1, column=0, columnspan=3, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=0, minsize=280)
        content.grid_columnconfigure(1, weight=2, minsize=520)
        content.grid_columnconfigure(2, weight=1, minsize=420)

        self._build_left_panel(content)
        self._build_center_panel(content)
        self._build_right_panel(content)

    def _build_control_panel(self, root: ttk.Frame) -> None:
        """Build control panel with year, event, driver selection and load button."""
        controls = ttk.LabelFrame(root, text="Selection", padding=10)
        controls.grid(row=0, column=0, columnspan=3, sticky="ew")

        self.parent.year_var = tk.IntVar(value=2024)
        ttk.Label(controls, text="Year").grid(row=0, column=0, sticky="w")
        self.parent.year_cb = ttk.Combobox(
            controls, textvariable=self.parent.year_var, width=10, state="readonly"
        )
        self.parent.year_cb.grid(row=0, column=1, sticky="w")
        self.parent.year_cb.bind(
            "<<ComboboxSelected>>", lambda _: self.parent.handlers.on_year_changed()
        )

        ttk.Label(controls, text="Grand Prix").grid(row=0, column=2, sticky="w", padx=(20, 0))
        self.parent.event_var = tk.StringVar()
        self.parent.event_combo = ttk.Combobox(
            controls, textvariable=self.parent.event_var, width=35, state="readonly"
        )
        self.parent.event_combo.grid(row=0, column=3, sticky="w")
        self.parent.event_combo.bind(
            "<<ComboboxSelected>>", lambda _: self.parent.handlers.on_event_changed()
        )

        ttk.Label(controls, text="Driver").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.parent.driver_var = tk.StringVar()
        self.parent.driver_combo = ttk.Combobox(
            controls, textvariable=self.parent.driver_var, width=35, state="readonly"
        )
        self.parent.driver_combo.grid(row=1, column=1, columnspan=3, sticky="w", pady=(8, 0))

        self.parent.load_btn = ttk.Button(
            controls, text="Load & Analyze", command=self.parent.handlers.on_load_clicked
        )
        self.parent.load_btn.grid(row=2, column=3, sticky="e", pady=(10, 0))

        self.parent.status_var = tk.StringVar(value="Ready.")
        ttk.Label(controls, textvariable=self.parent.status_var).grid(
            row=2, column=0, columnspan=3, sticky="w"
        )

    def _build_left_panel(self, content: ttk.Frame) -> None:
        """Build left scrollable info panel with multiple info boxes."""
        left_outer = ttk.Frame(content)
        left_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        left_outer.grid_rowconfigure(0, weight=1)
        left_outer.grid_columnconfigure(0, weight=1)

        self.parent.left_canvas = tk.Canvas(left_outer, highlightthickness=0, borderwidth=0)
        left_vsb = ttk.Scrollbar(
            left_outer, orient=tk.VERTICAL, command=self.parent.left_canvas.yview
        )
        self.parent.left_inner = ttk.Frame(self.parent.left_canvas)
        self.parent.left_win = self.parent.left_canvas.create_window(
            (0, 0), window=self.parent.left_inner, anchor="nw"
        )

        def _on_left_inner_configure(event=None):
            self.parent.left_canvas.configure(scrollregion=self.parent.left_canvas.bbox("all"))

        def _on_left_canvas_configure(event):
            self.parent.left_canvas.itemconfigure(self.parent.left_win, width=event.width)

        self.parent.left_inner.bind("<Configure>", _on_left_inner_configure)
        self.parent.left_canvas.bind("<Configure>", _on_left_canvas_configure)
        self.parent.left_canvas.grid(row=0, column=0, sticky="nsew")
        left_vsb.grid(row=0, column=1, sticky="ns")
        self.parent.left_canvas.configure(yscrollcommand=left_vsb.set)

        # Info boxes in left panel
        self.parent.gp_info_frame = ttk.LabelFrame(
            self.parent.left_inner, text="Grand Prix Info", padding=10
        )
        self.parent.gp_info_frame.pack(fill=tk.X, pady=(0, 10))

        self.parent.position_frame = ttk.LabelFrame(
            self.parent.left_inner, text="Position", padding=10
        )
        self.parent.position_frame.pack(fill=tk.X, pady=(0, 10))

        self.parent.performance_frame = ttk.LabelFrame(
            self.parent.left_inner, text="Driver Performance", padding=10
        )
        self.parent.performance_frame.pack(fill=tk.X, pady=(0, 10))

        self.parent.sectors_frame = ttk.LabelFrame(
            self.parent.left_inner, text="Sector Times", padding=10
        )
        self.parent.sectors_frame.pack(fill=tk.X, pady=(0, 10))

        self.parent.teammate_frame = ttk.LabelFrame(
            self.parent.left_inner, text="Teammate Comparison", padding=10
        )
        self.parent.teammate_frame.pack(fill=tk.X, pady=(0, 10))

    def _build_center_panel(self, content: ttk.Frame) -> None:
        """Build center charts panel with scrollable matplotlib canvas."""
        charts_outer = ttk.LabelFrame(content, text="Charts", padding=8)
        charts_outer.grid(row=0, column=1, sticky="nsew", padx=(0, 10))
        charts_outer.grid_rowconfigure(0, weight=1)
        charts_outer.grid_columnconfigure(0, weight=1)

        self.parent.charts_canvas_widget = tk.Canvas(
            charts_outer, highlightthickness=0, borderwidth=0
        )
        charts_vsb = ttk.Scrollbar(
            charts_outer, orient=tk.VERTICAL, command=self.parent.charts_canvas_widget.yview
        )
        self.parent.charts_inner = ttk.Frame(self.parent.charts_canvas_widget)
        self.parent.charts_win = self.parent.charts_canvas_widget.create_window(
            (0, 0), window=self.parent.charts_inner, anchor="nw"
        )

        def _on_charts_inner_configure(event=None):
            self.parent.charts_canvas_widget.configure(
                scrollregion=self.parent.charts_canvas_widget.bbox("all")
            )

        def _on_charts_canvas_configure(event):
            self.parent.charts_canvas_widget.itemconfigure(
                self.parent.charts_win, width=event.width
            )

        self.parent.charts_inner.bind("<Configure>", _on_charts_inner_configure)
        self.parent.charts_canvas_widget.bind("<Configure>", _on_charts_canvas_configure)
        self.parent.charts_canvas_widget.grid(row=0, column=0, sticky="nsew")
        charts_vsb.grid(row=0, column=1, sticky="ns")
        self.parent.charts_canvas_widget.configure(yscrollcommand=charts_vsb.set)

        self.parent._charts_toolbar_host = ttk.Frame(self.parent.charts_inner)
        self.parent._charts_toolbar_host.pack(side=tk.TOP, fill=tk.X)

        self.parent.charts_canvas = FigureCanvasTkAgg(
            self.parent.charts_figure, master=self.parent.charts_inner
        )
        self.parent.charts_canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.parent.charts_canvas.get_tk_widget().configure(height=1400)

        self.parent.charts_toolbar = NavigationToolbar2Tk(
            self.parent.charts_canvas, self.parent._charts_toolbar_host
        )
        self.parent.charts_toolbar.update()
        self.parent.charts_toolbar.pack(side=tk.TOP, fill=tk.X)

    def _build_right_panel(self, content: ttk.Frame) -> None:
        """Build right track map panel."""
        map_outer = ttk.LabelFrame(content, text="Track Map", padding=8)
        map_outer.grid(row=0, column=2, sticky="nsew")
        map_outer.grid_rowconfigure(0, weight=1)
        map_outer.grid_columnconfigure(0, weight=1)
        map_outer.configure(width=420)

        self.parent.map_canvas = FigureCanvasTkAgg(
            self.parent.map_figure, master=map_outer
        )
        self.parent.map_canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self.parent.map_canvas.get_tk_widget().configure(width=420, height=700)
