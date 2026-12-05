"""Small pure-Python formatting helpers (no Streamlit dependency)."""
from __future__ import annotations

from . import config as C


def fmt_pkr(x: float) -> str:
    return f"PKR {int(round(x)):,}"


def months_text(months: list[str], empty: str = "Year-round") -> str:
    """['Apr','May','Jun','Sep'] -> 'Apr–Jun, Sep'. Handles wrap-around (Nov..Mar)."""
    idx = sorted({C.MONTHS.index(m) for m in months if m in C.MONTHS})
    if not idx:
        return empty
    if len(idx) == 12:
        return "Year-round"
    runs, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i == prev + 1:
            prev = i
            continue
        runs.append((start, prev))
        start = prev = i
    runs.append((start, prev))
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == 11:
        runs = [(runs[-1][0], runs[0][1])] + runs[1:-1]
    return ", ".join(C.MONTHS[a] if a == b else f"{C.MONTHS[a]}–{C.MONTHS[b]}" for a, b in runs)
