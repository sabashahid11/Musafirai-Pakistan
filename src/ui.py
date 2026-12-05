"""Streamlit helpers shared by all pages.

This is the only module (besides ``app.py`` and ``views/``) that imports Streamlit, so the
analytics code in the other modules stays easy to test and reuse in the notebook.
"""
from __future__ import annotations

import os

import pandas as pd
import streamlit as st

from . import config as C
from .data import load_activity_costs, load_destinations, load_meta
from .formatting import fmt_pkr, months_text

PAGES = {
    "home": "views/home.py",
    "explorer": "views/explorer.py",
    "suggestions": "views/suggestions.py",
    "itinerary": "views/itinerary.py",
    "budget": "views/budget_page.py",
    "weather": "views/weather_page.py",
    "map": "views/map_page.py",
    "compare": "views/compare.py",
    "insights": "views/insights.py",
}

DEFAULT_PROFILE = {
    "travellers": 2, "days": 4, "month": None, "budget_pp": 40000, "tier": "Standard",
    "traveller_type": "Friends", "environments": [], "activities": [], "discovery": 0.5, "access_tolerance": 1,
}


# ------------------------------------------------------------------------------ cached data
@st.cache_data(show_spinner=False)
def get_destinations() -> pd.DataFrame:
    return load_destinations()


@st.cache_data(show_spinner=False)
def get_activity_costs() -> pd.DataFrame:
    return load_activity_costs()


@st.cache_data(show_spinner=False)
def get_meta() -> dict:
    return load_meta()


def get_secret(name: str, default: str | None = None) -> str | None:
    """Look in environment variables first, then Streamlit secrets (which may not exist locally)."""
    value = os.environ.get(name)
    if value:
        return value
    try:
        return st.secrets[name]
    except Exception:  # no secrets file, or key missing
        return default


# ------------------------------------------------------------------------------ session state
def get_profile() -> dict:
    return {**DEFAULT_PROFILE, **st.session_state.get("profile", {})}


def set_profile(profile: dict) -> None:
    st.session_state["profile"] = profile


def pick_destination(label: str, names: list[str]) -> str:
    """Destination selectbox that remembers the last-focused destination across pages."""
    focus = st.session_state.get("focus_destination")
    index = names.index(focus) if focus in names else 0
    choice = st.selectbox(label, names, index=index)
    st.session_state["focus_destination"] = choice
    return choice


def go(page_key: str, destination: str | None = None) -> None:
    """Jump to another page, optionally focusing a destination."""
    if destination:
        st.session_state["focus_destination"] = destination
    st.switch_page(PAGES[page_key])


# ------------------------------------------------------------------------------ components
def page_header(title: str, subtitle: str = "", icon: str = "") -> None:
    st.title(f"{icon} {title}".strip())
    if subtitle:
        st.caption(subtitle)


def disclaimer(kind: str = "safety") -> None:
    st.caption("⚠️ " + (C.COST_DISCLAIMER if kind == "cost" else C.SAFETY_DISCLAIMER))


def destination_card(row, key: str, actions: bool = True, extra_lines: list[str] | None = None,
                     caveats: list[str] | None = None, match: float | None = None,
                     rank: int | None = None) -> None:
    """A bordered card summarising one destination, with quick-jump buttons."""
    with st.container(border=True):
        prefix = f"#{rank} · " if rank else ""
        st.markdown(f"#### {prefix}{row['name']}")
        if match is not None:
            st.progress(min(max(match / 100, 0.0), 1.0), text=f"{match:.0f}% match for your preferences")
        st.caption(f"{row['province']} · {row['environment']} · {row['accessibility']} access · "
                   f"{row['budget_category']} budget · ~{fmt_pkr(row['daily_cost_pp'])}/person/day")
        st.write(row["description"])
        for line in extra_lines or []:
            st.markdown(f"✅ {line}")
        for line in caveats or []:
            st.markdown(f"⚠️ {line}")
        st.markdown(f"**Best months:** {months_text(list(row['best_months']))}  \n"
                    f"**Suggested stay:** {row['min_days']}–{row['ideal_days']} days")
        with st.expander("More details"):
            st.markdown(f"**Highlights:** {', '.join(row['attractions'])}")
            st.markdown(f"**Activities:** {', '.join(row['activities'])}")
            st.markdown(f"**Good for:** {', '.join(row['suits'])}")
            if row["poor_months"]:
                st.markdown(f"**Usually best avoided:** {months_text(list(row['poor_months']))}")
            if row["travel_note"]:
                st.info(row["travel_note"])
        if actions:
            c1, c2, c3 = st.columns(3)
            if c1.button(" Itinerary", key=f"{key}_itin"):
                go("itinerary", row["name"])
            if c2.button(" Budget", key=f"{key}_budget"):
                go("budget", row["name"])
            if c3.button(" Weather", key=f"{key}_wx"):
                go("weather", row["name"])
