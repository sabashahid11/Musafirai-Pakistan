"""Coordinate sanity-checking against the free Open-Meteo geocoding API.

Used by ``scripts/verify_coordinates.py``. Coordinates in the curated dataset were entered by
hand, so this gives you a quick, repeatable way to spot any that are far from where a geocoder
thinks the place is. A flag means "go and look", not "this is wrong": remote valleys are often
missing from geocoders or sit a few km from the named village.
"""
from __future__ import annotations

import math
import time

import pandas as pd
import requests

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dlmb = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def geocode_candidates(query: str, session=None, timeout: int = 10) -> list[dict]:
    """Pakistani matches for ``query`` as [{name, lat, lon, admin1}]."""
    http = session or requests
    resp = http.get(GEOCODE_URL, params={"name": query, "count": 10, "language": "en", "format": "json"},
                    timeout=timeout)
    resp.raise_for_status()
    results = resp.json().get("results") or []
    return [{"name": r.get("name", ""), "lat": r["latitude"], "lon": r["longitude"], "admin1": r.get("admin1", "")}
            for r in results if r.get("country_code") == "PK" and "latitude" in r and "longitude" in r]


def check_coordinates(df: pd.DataFrame, threshold_km: float = 40.0, session=None, pause: float = 0.3,
                      sleep=time.sleep) -> pd.DataFrame:
    """Compare each destination with its nearest geocoder match (using the ``geo_query`` column)."""
    rows = []
    for _, r in df.iterrows():
        query = r.get("geo_query") or r["name"]
        try:
            cands = geocode_candidates(query, session)
        except (requests.RequestException, ValueError) as exc:
            rows.append({"name": r["name"], "query": query, "nearest_match": f"error: {exc.__class__.__name__}",
                         "distance_km": None, "status": "ERROR"})
            continue
        if not cands:
            rows.append({"name": r["name"], "query": query, "nearest_match": "", "distance_km": None,
                         "status": "NO MATCH"})
        else:
            best = min(cands, key=lambda c: haversine_km(r["lat"], r["lon"], c["lat"], c["lon"]))
            d = haversine_km(r["lat"], r["lon"], best["lat"], best["lon"])
            rows.append({"name": r["name"], "query": query, "nearest_match": f"{best['name']} ({best['admin1']})",
                         "distance_km": round(d, 1), "status": "OK" if d <= threshold_km else "REVIEW"})
        sleep(pause)
    return pd.DataFrame(rows)
