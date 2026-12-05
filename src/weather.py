"""Weather forecasts from Open-Meteo (https://open-meteo.com, free, no API key).

Open-Meteo data is licensed CC BY 4.0 and the free API is for non-commercial use, which fits
a course project. Please keep the attribution visible in the app.
"""
from __future__ import annotations

import pandas as pd
import requests

from . import config as C

DAILY_VARS = ["weather_code", "temperature_2m_max", "temperature_2m_min", "precipitation_sum",
              "precipitation_probability_max", "wind_speed_10m_max"]

# WMO weather interpretation codes -> (description, emoji)
WMO = {
    0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"), 3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"), 48: ("Rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"), 53: ("Drizzle", "🌦️"), 55: ("Heavy drizzle", "🌦️"),
    56: ("Freezing drizzle", "🌧️"), 57: ("Heavy freezing drizzle", "🌧️"),
    61: ("Light rain", "🌧️"), 63: ("Rain", "🌧️"), 65: ("Heavy rain", "🌧️"),
    66: ("Freezing rain", "🌧️"), 67: ("Heavy freezing rain", "🌧️"),
    71: ("Light snow", "🌨️"), 73: ("Snow", "🌨️"), 75: ("Heavy snow", "❄️"), 77: ("Snow grains", "🌨️"),
    80: ("Light showers", "🌦️"), 81: ("Showers", "🌧️"), 82: ("Violent showers", "⛈️"),
    85: ("Snow showers", "🌨️"), 86: ("Heavy snow showers", "❄️"),
    95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm with hail", "⛈️"), 99: ("Severe thunderstorm with hail", "⛈️"),
}


class WeatherError(RuntimeError):
    """Raised when the forecast cannot be fetched or parsed."""


def describe_code(code) -> tuple[str, str]:
    try:
        return WMO.get(int(code), ("Unknown", "❔"))
    except (TypeError, ValueError):
        return ("Unknown", "❔")


def parse_forecast(payload: dict) -> pd.DataFrame:
    """Turn an Open-Meteo JSON payload into a tidy daily DataFrame."""
    daily = payload.get("daily") if isinstance(payload, dict) else None
    if not daily or "time" not in daily:
        raise WeatherError("Unexpected response from the weather service.")
    df = pd.DataFrame({
        "date": pd.to_datetime(daily["time"]),
        "code": daily.get("weather_code", [None] * len(daily["time"])),
        "tmax_c": daily.get("temperature_2m_max"),
        "tmin_c": daily.get("temperature_2m_min"),
        "rain_mm": daily.get("precipitation_sum"),
        "rain_prob_pct": daily.get("precipitation_probability_max"),
        "wind_kmh": daily.get("wind_speed_10m_max"),
    })
    desc = df["code"].map(describe_code)
    df["summary"] = desc.map(lambda t: t[0])
    df["icon"] = desc.map(lambda t: t[1])
    return df


def fetch_forecast(lat: float, lon: float, days: int = 7, elevation_m: float | None = None,
                   timeout: int = 12, session=None) -> pd.DataFrame:
    """Fetch a daily forecast (1-16 days). ``elevation_m`` helps temperatures in high mountains."""
    params = {
        "latitude": round(float(lat), 4), "longitude": round(float(lon), 4),
        "daily": ",".join(DAILY_VARS), "timezone": "Asia/Karachi",
        "forecast_days": int(min(max(days, 1), 16)),
    }
    if elevation_m is not None:
        params["elevation"] = int(elevation_m)
    http = session or requests
    try:
        resp = http.get(C.OPEN_METEO_URL, params=params, timeout=timeout)
        resp.raise_for_status()
        return parse_forecast(resp.json())
    except requests.RequestException as exc:
        raise WeatherError(f"Could not reach the weather service ({exc.__class__.__name__}).") from exc
    except ValueError as exc:  # invalid JSON
        raise WeatherError("The weather service returned an unreadable response.") from exc


def heads_up(df: pd.DataFrame) -> list[str]:
    """Plain-language alerts derived from the forecast (simple thresholds, not official warnings)."""
    alerts: list[str] = []
    if df.empty:
        return alerts

    def days_where(mask):
        return ", ".join(d.strftime("%a %d %b") for d in df.loc[mask, "date"])

    heavy = (df["rain_mm"].fillna(0) >= 10) | (df["code"].isin([65, 67, 75, 82, 86, 95, 96, 99]))
    if heavy.any():
        alerts.append(f"Heavy rain, snow or storms possible on {days_where(heavy)}. Mountain roads can close; keep plans flexible.")
    if (df["tmax_c"].fillna(0) >= 40).any():
        alerts.append(f"Very hot (40°C or more) on {days_where(df['tmax_c'].fillna(0) >= 40)}. Plan outdoor sightseeing for early morning or evening and carry water.")
    if (df["tmin_c"].fillna(99) <= 0).any():
        alerts.append(f"Freezing nights (0°C or below) on {days_where(df['tmin_c'].fillna(99) <= 0)}. Pack proper cold-weather gear.")
    if (df["wind_kmh"].fillna(0) >= 40).any():
        alerts.append(f"Strong winds (40 km/h or more) on {days_where(df['wind_kmh'].fillna(0) >= 40)}. This can affect boats, flights and high passes.")
    return alerts


def summarise(df: pd.DataFrame) -> str:
    """One-line summary suitable for putting into an itinerary prompt."""
    if df.empty:
        return "No forecast available."
    return (f"Next {len(df)} days: highs {df['tmax_c'].min():.0f} to {df['tmax_c'].max():.0f}°C, "
            f"lows {df['tmin_c'].min():.0f} to {df['tmin_c'].max():.0f}°C, "
            f"{int((df['rain_mm'].fillna(0) >= 1).sum())} day(s) with rain or snow.")
