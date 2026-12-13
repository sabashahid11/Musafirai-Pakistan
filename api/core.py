"""Shared data access + JSON serialisation helpers for the API and the AI agent."""
from __future__ import annotations

import difflib
import math
import re
from functools import lru_cache

import numpy as np
import pandas as pd

from src import config as C
from src.data import load_activity_costs, load_destinations, load_meta

from .images import WIKI_TITLES


@lru_cache(maxsize=1)
def destinations() -> pd.DataFrame:
    return load_destinations()


@lru_cache(maxsize=1)
def activity_costs() -> pd.DataFrame:
    return load_activity_costs()


@lru_cache(maxsize=1)
def meta() -> dict:
    return load_meta()


def to_py(v):
    """Convert numpy / pandas scalars and containers into plain JSON-safe Python values."""
    if isinstance(v, (list, tuple)):
        return [to_py(x) for x in v]
    if isinstance(v, np.ndarray):
        return [to_py(x) for x in v.tolist()]
    if isinstance(v, dict):
        return {str(k): to_py(x) for k, x in v.items()}
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating, float)):
        f = float(v)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, pd.Timestamp):
        return v.date().isoformat()
    return v


SUMMARY_FIELDS = ["id", "name", "province", "region", "environment", "env_tags", "activities",
                  "description", "lat", "lon", "popularity", "accessibility", "best_months",
                  "min_days", "ideal_days", "daily_cost_pp", "budget_category"]


def summary(row) -> dict:
    out = {k: to_py(row[k]) for k in SUMMARY_FIELDS}
    out["wiki_title"] = WIKI_TITLES.get(out["id"])
    return out


def detail(row) -> dict:
    out = {k: to_py(row[k]) for k in row.index if k not in ("search_text", "geo_query")}
    out["wiki_title"] = WIKI_TITLES.get(out["id"])
    return out


def get_row(dest_id: str):
    df = destinations()
    hit = df[df["id"] == dest_id]
    if hit.empty:
        return None
    return hit.iloc[0]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", str(text).lower()).strip()


def resolve(name_or_id: str):
    """Find a destination by id, exact name, partial name or a fuzzy match (for the AI agent)."""
    if not name_or_id:
        return None
    df = destinations()
    row = get_row(str(name_or_id))
    if row is not None:
        return row
    q = _norm(name_or_id)
    names = df["name"].map(_norm)
    exact = df[names == q]
    if not exact.empty:
        return exact.iloc[0]
    contains = df[names.str.contains(re.escape(q), regex=True) | df["region"].map(_norm).eq(q)]
    if not contains.empty:
        return contains.sort_values("popularity", ascending=False).iloc[0]
    # every query word appears somewhere in the destination's searchable text
    words = q.split()
    if words:
        mask = df["search_text"].map(lambda t: all(w in _norm(t) for w in words))
        if mask.any():
            return df[mask].sort_values("popularity", ascending=False).iloc[0]
    close = difflib.get_close_matches(q, names.tolist(), n=1, cutoff=0.55)
    if close:
        return df[names == close[0]].iloc[0]
    return None


def filter_destinations(q: str | None = None, environment: str | None = None, province: str | None = None,
                        budget: str | None = None, activity: str | None = None, month: str | None = None,
                        access: str | None = None) -> pd.DataFrame:
    df = destinations()
    mask = pd.Series(True, index=df.index)
    if q:
        words = _norm(q).split()
        text = df["search_text"].map(_norm)
        mask &= text.map(lambda t: all(w in t for w in words))
    if environment:
        mask &= df["env_tags"].map(lambda t: environment in t)
    if province:
        mask &= df["province"] == province
    if budget:
        mask &= df["budget_category"] == budget
    if activity:
        mask &= df["activities"].map(lambda t: activity in t)
    if month:
        mask &= df["best_months"].map(lambda t: month in t)
    if access:
        mask &= df["accessibility"] == access
    return df[mask]


def sort_destinations(df: pd.DataFrame, sort: str | None) -> pd.DataFrame:
    if sort == "price_asc":
        return df.sort_values(["daily_cost_pp", "popularity"], ascending=[True, False])
    if sort == "price_desc":
        return df.sort_values("daily_cost_pp", ascending=False)
    if sort == "hidden":
        return df.sort_values(["offbeat_score", "popularity"], ascending=[False, True])
    if sort == "name":
        return df.sort_values("name")
    return df.sort_values(["popularity", "n_activities"], ascending=[False, False])  # "popular"


def vocab() -> dict:
    df = destinations()
    return {
        "environments": C.ENVIRONMENTS, "activities": C.ACTIVITIES, "months": C.MONTHS,
        "provinces": [p for p in C.PROVINCES if p in set(df["province"])],
        "accessibility": C.ACCESSIBILITY, "traveller_types": C.TRAVELLER_TYPES,
        "budget_categories": C.BUDGET_CATEGORIES, "comfort_tiers": C.COMFORT_TIERS,
        "access_tolerance": [{"label": k, "value": v} for k, v in C.ACCESS_TOLERANCE.items()],
        "weight_labels": C.WEIGHT_LABELS, "default_weights": C.DEFAULT_WEIGHTS,
        "env_colors": C.ENV_COLORS,
        "cost_disclaimer": C.COST_DISCLAIMER.replace("*", ""), "safety_disclaimer": C.SAFETY_DISCLAIMER,
        "destination_count": int(len(df)),
    }
