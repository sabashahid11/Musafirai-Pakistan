"""Data cleaning, validation and feature engineering.

``clean_destinations`` turns the raw CSV into the analysis-ready table that the app, the
notebook and the SQLite database all share. It is deliberately defensive: if you later
append rows from another source (e.g. a Kaggle tourism dataset you reshape into the same
columns) the same function will normalise labels, reject impossible coordinates, fill gaps
and tell you exactly what it changed via the returned *report*.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from . import config as C

LIST_COLUMNS = ["env_tags", "activities", "attractions", "suits", "best_months", "poor_months"]
COST_COLUMNS = ["stay_budget", "stay_mid", "stay_comfort", "food_pp", "transport_pp"]
NUMERIC_COLUMNS = ["lat", "lon", "elevation_m", "popularity", "min_days", "ideal_days"] + COST_COLUMNS
REQUIRED_COLUMNS = [
    "name", "province", "environment", "env_tags", "activities", "description", "lat", "lon",
    "popularity", "accessibility", "best_months", "min_days", "ideal_days", "suits",
] + COST_COLUMNS


def slugify(text: str) -> str:
    """'Hunza Valley (Karimabad)' -> 'hunza-valley-karimabad'."""
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def split_list(value) -> list[str]:
    """Split a pipe-separated cell into a clean list ('' / NaN -> [])."""
    if value is None or (isinstance(value, float) and np.isnan(value)) or pd.isna(value):
        return []
    return [p.strip() for p in str(value).split("|") if p.strip()]


def _canon(tokens: list[str], vocab: list[str], field: str, unknown: dict) -> list[str]:
    """Map tokens onto a controlled vocabulary (case-insensitive); log what cannot be mapped."""
    lookup = {v.lower(): v for v in vocab}
    out: list[str] = []
    for tok in tokens:
        hit = lookup.get(tok.lower())
        if hit is None:
            unknown.setdefault(field, set()).add(tok)
        elif hit not in out:
            out.append(hit)
    return out


def _canon_months(tokens: list[str], field: str, unknown: dict) -> list[str]:
    out: list[str] = []
    for tok in tokens:
        key = tok[:3].title()
        if key in C.MONTHS:
            if key not in out:
                out.append(key)
        else:
            unknown.setdefault(field, set()).add(tok)
    # keep calendar order
    return [m for m in C.MONTHS if m in out]


def _strip_strings(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Trim and collapse whitespace in every text column. Returns (df, number of cells changed)."""
    changed = 0
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            continue
        before = df[col]
        after = before.map(lambda v: re.sub(r"\s+", " ", v).strip() if isinstance(v, str) else v)
        changed += int((before.fillna("") != after.fillna("")).sum())
        df[col] = after
    return df, changed


def budget_category(daily_cost: float) -> str:
    low, high = C.BUDGET_CATEGORY_CUTS
    if daily_cost < low:
        return "Budget"
    if daily_cost < high:
        return "Moderate"
    return "Premium"


def clean_destinations(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean the raw destinations table.

    Returns
    -------
    (clean_df, report)
        ``clean_df`` has list-valued columns (``LIST_COLUMNS``) as Python lists and several
        derived features. ``report`` is a JSON-serialisable dict describing every fix.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Raw destinations file is missing required columns: {missing}")

    report: dict = {
        "rows_in": int(len(raw)), "whitespace_cells_fixed": 0, "duplicates_removed": [],
        "rows_dropped": [], "unknown_labels_removed": {}, "values_imputed": {},
        "month_overlaps_fixed": [], "day_ranges_fixed": [],
    }
    df = raw.copy()
    df, report["whitespace_cells_fixed"] = _strip_strings(df)

    # --- duplicates (same name, ignoring case) -------------------------------------------------
    key = df["name"].str.lower()
    dup_mask = key.duplicated(keep="first")
    report["duplicates_removed"] = df.loc[dup_mask, "name"].tolist()
    df = df.loc[~dup_mask].copy()

    # --- numeric coercion ----------------------------------------------------------------------
    for col in NUMERIC_COLUMNS:
        if col not in df.columns:
            df[col] = np.nan
        df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    for col in COST_COLUMNS:  # a cost of zero or less is a data error, not a free hotel
        df.loc[df[col] <= 0, col] = np.nan

    # --- province ------------------------------------------------------------------------------
    df["province"] = df["province"].map(lambda p: C.PROVINCE_ALIASES.get(str(p).lower(), None))
    bad = df["province"].isna()
    for n in df.loc[bad, "name"]:
        report["rows_dropped"].append({"name": n, "reason": "unrecognised province"})
    df = df.loc[~bad].copy()

    # --- coordinates ---------------------------------------------------------------------------
    lat_min, lat_max, lon_min, lon_max = C.PAKISTAN_BBOX
    bad = ~(df["lat"].between(lat_min, lat_max) & df["lon"].between(lon_min, lon_max))
    for n in df.loc[bad, "name"]:
        report["rows_dropped"].append({"name": n, "reason": "coordinates missing or outside Pakistan"})
    df = df.loc[~bad].copy()

    # --- categorical / multi-valued fields ------------------------------------------------------
    unknown: dict = {}
    df["accessibility"] = df["accessibility"].map(
        lambda a: str(a).title() if str(a).title() in C.ACCESSIBILITY else None)
    n_bad_acc = int(df["accessibility"].isna().sum())
    if n_bad_acc:
        report["values_imputed"]["accessibility"] = n_bad_acc
        df["accessibility"] = df["accessibility"].fillna("Moderate")

    df["env_tags"] = df["env_tags"].map(lambda v: _canon(split_list(v), C.ENVIRONMENTS, "env_tags", unknown))
    def _primary(env, tags):
        got = _canon([str(env)], C.ENVIRONMENTS, "environment", unknown)
        return got[0] if got else (tags[0] if tags else None)

    df["environment"] = [_primary(e, t) for e, t in zip(df["environment"], df["env_tags"])]
    no_env = df["environment"].isna()
    for n in df.loc[no_env, "name"]:
        report["rows_dropped"].append({"name": n, "reason": "no valid environment"})
    df = df.loc[~no_env].copy()
    # the primary environment must also appear in the tag list (and come first)
    df["env_tags"] = [[e] + [t for t in tags if t != e] for e, tags in zip(df["environment"], df["env_tags"])]

    df["activities"] = df["activities"].map(lambda v: _canon(split_list(v), C.ACTIVITIES, "activities", unknown))
    df["suits"] = df["suits"].map(lambda v: _canon(split_list(v), C.TRAVELLER_TYPES, "suits", unknown))
    df["attractions"] = df["attractions"].map(split_list) if "attractions" in df.columns else [[] for _ in range(len(df))]
    df["best_months"] = df["best_months"].map(lambda v: _canon_months(split_list(v), "best_months", unknown))
    if "poor_months" not in df.columns:
        df["poor_months"] = ""
    df["poor_months"] = df["poor_months"].map(lambda v: _canon_months(split_list(v), "poor_months", unknown))
    report["unknown_labels_removed"] = {k: sorted(v) for k, v in unknown.items()}

    fixed_poor = []
    for name, best, poor in zip(df["name"], df["best_months"], df["poor_months"]):
        overlap = [m for m in poor if m in best]
        if overlap:
            report["month_overlaps_fixed"].append(name)
        fixed_poor.append([m for m in poor if m not in overlap])
    df["poor_months"] = fixed_poor

    # --- numeric repair ------------------------------------------------------------------------
    df["popularity"] = df["popularity"].fillna(3).round().clip(1, 5).astype(int)
    for col in COST_COLUMNS + ["elevation_m"]:
        n_missing = int(df[col].isna().sum())
        if n_missing:
            df[col] = df[col].fillna(df.groupby("province")[col].transform("median")).fillna(df[col].median())
            report["values_imputed"][col] = n_missing
    df["min_days"] = df["min_days"].fillna(1).clip(lower=1).round().astype(int)
    df["ideal_days"] = df["ideal_days"].fillna(df["min_days"]).round().astype(int)
    swapped = df["ideal_days"] < df["min_days"]
    report["day_ranges_fixed"] = df.loc[swapped, "name"].tolist()
    df.loc[swapped, "ideal_days"] = df.loc[swapped, "min_days"]
    for col in COST_COLUMNS + ["elevation_m"]:
        df[col] = df[col].round().astype(int)

    # --- text fields ---------------------------------------------------------------------------
    for col in ["region", "travel_note", "geo_query"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("")

    # --- feature engineering -------------------------------------------------------------------
    df["id"] = df["name"].map(slugify)
    df["daily_cost_pp"] = (df["stay_mid"] / C.PEOPLE_PER_ROOM + df["food_pp"] + df["transport_pp"]).round().astype(int)
    df["budget_category"] = df["daily_cost_pp"].map(budget_category)
    df["offbeat_score"] = ((5 - df["popularity"]) / 4).round(2)
    df["accessibility_level"] = df["accessibility"].map({a: i for i, a in enumerate(C.ACCESSIBILITY)}).astype(int)
    df["n_best_months"] = df["best_months"].map(len)
    df["n_activities"] = df["activities"].map(len)
    df["search_text"] = (
        df["name"] + " " + df["region"] + " " + df["province"] + " "
        + df["attractions"].map(" ".join) + " " + df["description"]
    ).str.lower()

    ordered = (["id", "name", "province", "region", "environment", "env_tags", "activities", "attractions",
                "description", "lat", "lon", "elevation_m", "popularity", "offbeat_score", "accessibility",
                "accessibility_level", "best_months", "poor_months", "n_best_months", "n_activities",
                "min_days", "ideal_days", "suits"] + COST_COLUMNS
               + ["daily_cost_pp", "budget_category", "travel_note", "geo_query", "search_text"])
    df = df[ordered].reset_index(drop=True)
    report["rows_out"] = int(len(df))
    return df, report


def clean_activity_costs(raw: pd.DataFrame) -> pd.DataFrame:
    """Validate the activity cost table (unit, capacity, ordered low/high)."""
    df = raw.copy()
    df, _ = _strip_strings(df)
    df = df[df["activity"].isin(C.ACTIVITIES)].copy()
    df = df[df["unit"].isin(["per_person", "per_group"])].copy()
    for col in ["group_capacity", "cost_low", "cost_high"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["cost_low", "cost_high"]).copy()
    lo, hi = df[["cost_low", "cost_high"]].min(axis=1), df[["cost_low", "cost_high"]].max(axis=1)
    df["cost_low"], df["cost_high"] = lo.astype(int), hi.astype(int)
    df["group_capacity"] = df["group_capacity"].fillna(1).clip(lower=1).astype(int)
    df["note"] = df["note"].fillna("")
    return df.drop_duplicates("activity").reset_index(drop=True)
