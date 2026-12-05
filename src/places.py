"""Optional nearby-attraction lookup via OpenTripMap (https://opentripmap.io).

Needs a free API key (``OPENTRIPMAP_API_KEY``). The app works without it: the curated
attractions stored in the database are always shown; OpenTripMap simply adds more points
around the selected destination on the map.
"""
from __future__ import annotations

import requests

from . import config as C


class PlacesError(RuntimeError):
    pass


def parse_places(payload) -> list[dict]:
    """Normalise an OpenTripMap ``radius`` response (format=json) to a list of simple dicts."""
    if not isinstance(payload, list):
        raise PlacesError("Unexpected response from OpenTripMap.")
    out = []
    for item in payload:
        point = item.get("point") or {}
        name = (item.get("name") or "").strip()
        if not name or "lat" not in point or "lon" not in point:
            continue
        out.append({"name": name, "lat": float(point["lat"]), "lon": float(point["lon"]),
                    "kinds": str(item.get("kinds", "")).replace("_", " "),
                    "rate": item.get("rate"), "dist_m": int(item.get("dist", 0))})
    return out


def nearby_attractions(lat: float, lon: float, api_key: str, radius_m: int = 15000, limit: int = 25,
                       timeout: int = 10, session=None) -> list[dict]:
    if not api_key:
        raise PlacesError("No OpenTripMap API key configured.")
    params = {"radius": int(radius_m), "lon": lon, "lat": lat, "kinds": "interesting_places",
              "rate": "2", "format": "json", "limit": int(limit), "apikey": api_key}
    http = session or requests
    try:
        resp = http.get(C.OPENTRIPMAP_URL, params=params, timeout=timeout)
        resp.raise_for_status()
        return parse_places(resp.json())
    except requests.RequestException as exc:
        raise PlacesError(f"Could not reach OpenTripMap ({exc.__class__.__name__}).") from exc
    except ValueError as exc:
        raise PlacesError("OpenTripMap returned an unreadable response.") from exc
