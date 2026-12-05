"""SQLite persistence layer.

The raw CSVs are cleaned (``src.cleaning``) and written to a small SQLite database so the
Streamlit app reads one tidy, typed source instead of re-parsing CSVs on every run.

Tables
------
destinations    one row per destination (multi-valued fields stored as pipe-separated text)
activity_costs  illustrative cost per activity (per person or per group)
meta            build timestamp and the cleaning report (JSON)
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from . import config as C
from .cleaning import LIST_COLUMNS, clean_activity_costs, clean_destinations, split_list


def build_database(raw_destinations: Path = C.RAW_DESTINATIONS,
                   raw_costs: Path = C.RAW_ACTIVITY_COSTS,
                   db_path: Path = C.DB_PATH) -> dict:
    """Clean the raw CSVs and (re)create the SQLite database. Returns the cleaning report."""
    raw = pd.read_csv(raw_destinations)
    clean, report = clean_destinations(raw)
    costs = clean_activity_costs(pd.read_csv(raw_costs))

    to_store = clean.copy()
    for col in LIST_COLUMNS:
        to_store[col] = to_store[col].map("|".join)

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as con:
        to_store.to_sql("destinations", con, if_exists="replace", index=False)
        costs.to_sql("activity_costs", con, if_exists="replace", index=False)
        meta = pd.DataFrame({
            "key": ["built_at_utc", "cleaning_report"],
            "value": [datetime.now(timezone.utc).isoformat(timespec="seconds"), json.dumps(report)],
        })
        meta.to_sql("meta", con, if_exists="replace", index=False)
        con.execute("CREATE INDEX IF NOT EXISTS idx_dest_province ON destinations(province)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_dest_env ON destinations(environment)")
        con.commit()
    return report


def ensure_database(db_path: Path = C.DB_PATH) -> Path:
    """Build the database if it does not exist yet (e.g. first run on a fresh deployment)."""
    if not Path(db_path).exists():
        build_database(db_path=db_path)
    return Path(db_path)


def load_destinations(db_path: Path = C.DB_PATH) -> pd.DataFrame:
    """Load destinations with multi-valued columns restored to Python lists."""
    ensure_database(db_path)
    with closing(sqlite3.connect(db_path)) as con:
        df = pd.read_sql_query("SELECT * FROM destinations", con)
    for col in LIST_COLUMNS:
        df[col] = df[col].map(split_list)
    return df


def load_activity_costs(db_path: Path = C.DB_PATH) -> pd.DataFrame:
    ensure_database(db_path)
    with closing(sqlite3.connect(db_path)) as con:
        return pd.read_sql_query("SELECT * FROM activity_costs", con)


def load_meta(db_path: Path = C.DB_PATH) -> dict:
    """Return {'built_at_utc': str, 'cleaning_report': dict}."""
    ensure_database(db_path)
    with closing(sqlite3.connect(db_path)) as con:
        rows = con.execute("SELECT key, value FROM meta").fetchall()
    meta = dict(rows)
    if "cleaning_report" in meta:
        meta["cleaning_report"] = json.loads(meta["cleaning_report"])
    return meta
