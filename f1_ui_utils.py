"""Utility methods and formatting helpers for F1 analytics UI."""

from __future__ import annotations

from typing import Dict, List, Optional
import tkinter as tk
from tkinter import ttk


class UIUtils:
    """Utility methods for UI operations and text formatting."""

    def __init__(self, parent):
        self.parent = parent

    def clear_boxes(self) -> None:
        """Clear all info boxes (gp info, position, performance, sectors, teammate)."""
        for box_frame in [
            self.parent.gp_info_frame,
            self.parent.position_frame,
            self.parent.performance_frame,
            self.parent.sectors_frame,
            self.parent.teammate_frame,
        ]:
            for widget in box_frame.winfo_children():
                widget.destroy()

    def write_row(
        self, frame: tk.Frame, label: str, value: str, label_width: int = 18
    ) -> None:
        """Write a label-value row to a frame."""
        row_frame = ttk.Frame(frame)
        row_frame.pack(side=tk.TOP, fill=tk.X, padx=2, pady=1)
        ttk.Label(row_frame, text=label, width=label_width, anchor=tk.W).pack(
            side=tk.LEFT, fill=tk.X, expand=False
        )
        ttk.Label(row_frame, text=value, anchor=tk.W).pack(
            side=tk.LEFT, fill=tk.X, expand=True
        )

