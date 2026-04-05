"""Utility functions for data access and manipulation."""

from __future__ import annotations


def col_exists(df, col: str) -> bool:
    """Check if column exists in dataframe."""
    try:
        return col in df.columns
    except Exception:
        return False


def driver_mask(results_df, driver_code: str):
    """Create boolean mask for driver in results dataframe."""
    if col_exists(results_df, "Abbreviation"):
        return results_df["Abbreviation"].astype(str) == driver_code
    if col_exists(results_df, "Driver"):
        return results_df["Driver"].astype(str) == driver_code
    return None


def get_first_or_none(series_like):
    """Extract first element from series-like object or return None."""
    try:
        if hasattr(series_like, "iloc"):
            return series_like.iloc[0]
        return None
    except Exception:
        return None
