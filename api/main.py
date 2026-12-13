"""MusafirAI Pakistan: FastAPI backend.

Run in development:   uvicorn api.main:app --reload --port 8000
Interactive API docs: http://localhost:8000/docs

In production the same server also serves the built React frontend (frontend/dist), so the
whole app deploys as one service.
"""
from __future__ import annotations

import json
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src import charts
from src import config as C
from src.budget import compare_tiers, estimate_budget, pick_activities
from src.data import ensure_database
from src.itinerary import generate_itinerary, itinerary_to_markdown
from src.places import nearby_attractions
from src.recommender import Preferences, rank_destinations, similar_destinations
from src.weather import WeatherError, fetch_forecast, heads_up, summarise

from . import agent, core, settings

ensure_database()

app = FastAPI(title="MusafirAI Pakistan API", version="2.0",
              description="Personalised trip planning for Pakistan: destinations, recommender, budget, "
                          "weather, AI itineraries and an AI travel agent.")
app.add_middleware(CORSMiddleware, allow_origins=settings.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"])


def _fig(fig) -> dict:
    return json.loads(fig.to_json())


def _row_or_404(dest_id: str):
    row = core.get_row(dest_id)
    if row is None:
        raise HTTPException(404, f"Unknown destination '{dest_id}'")
    return row


# ------------------------------------------------------------------------------------- basics
@app.get("/api/health")
def health():
    return {"status": "ok", "ai_enabled": bool(settings.GEMINI_API_KEY), "model": settings.GEMINI_MODEL}


@app.get("/api/meta")
def meta():
    return {**core.vocab(), "ai_enabled": bool(settings.GEMINI_API_KEY),
            "map_places_enabled": bool(settings.OPENTRIPMAP_API_KEY),
            "data_built_at": core.meta().get("built_at_utc"), "agent_tools": agent.describe_tools()}


# ------------------------------------------------------------------------------------- destinations
@app.get("/api/destinations")
def list_destinations(q: str | None = None, environment: str | None = None, province: str | None = None,
                      budget: str | None = None, activity: str | None = None, month: str | None = None,
                      access: str | None = None,
                      sort: Literal["popular", "price_asc", "price_desc", "hidden", "name"] = "popular"):
    df = core.filter_destinations(q, environment, province, budget, activity, month, access)
    df = core.sort_destinations(df, sort)
    return {"count": int(len(df)), "results": [core.summary(r) for _, r in df.iterrows()]}


@app.get("/api/destinations/{dest_id}")
def get_destination(dest_id: str):
    row = _row_or_404(dest_id)
    sim = similar_destinations(core.destinations(), row["name"], k=4)
    quieter = similar_destinations(core.destinations(), row["name"], k=4, prefer_offbeat=True)
    return {**core.detail(row),
            "similar": [{**core.summary(r), "similarity": float(r["similarity"])} for _, r in sim.iterrows()],
            "similar_quieter": [{**core.summary(r), "similarity": float(r["similarity"])} for _, r in quieter.iterrows()]}


@app.get("/api/destinations/{dest_id}/places")
def get_places(dest_id: str):
    """Extra nearby attractions from OpenTripMap (only if OPENTRIPMAP_API_KEY is set)."""
    row = _row_or_404(dest_id)
    if not settings.OPENTRIPMAP_API_KEY:
        return {"enabled": False, "places": []}
    try:
        return {"enabled": True, "places": core.to_py(nearby_attractions(row["lat"], row["lon"], settings.OPENTRIPMAP_API_KEY))}
    except Exception as exc:  # external API problems should not break the page
        return {"enabled": True, "places": [], "error": str(exc)}


# ------------------------------------------------------------------------------------- recommender
class PrefsIn(BaseModel):
    environments: list[str] = []
    activities: list[str] = []
    budget_pp: float = Field(40000, ge=1000, le=2_000_000)
    days: int = Field(4, ge=1, le=30)
    travellers: int = Field(2, ge=1, le=50)
    month: str | None = None
    traveller_type: str = "Friends"
    tier: str = "Standard"
    discovery: float = Field(0.5, ge=0, le=1)
    access_tolerance: int = Field(1, ge=0, le=2)
    weights: dict[str, float] | None = None
    exclude_poor_season: bool = False
    strict_budget: bool = False
    top_k: int = Field(10, ge=1, le=49)


@app.post("/api/recommend")
def recommend(p: PrefsIn):
    prefs = Preferences(environments=p.environments, activities=p.activities, budget_pp=p.budget_pp, days=p.days,
                        travellers=p.travellers, month=p.month or None, traveller_type=p.traveller_type,
                        tier=p.tier, discovery=p.discovery, access_tolerance=p.access_tolerance, weights=p.weights)
    ranked = rank_destinations(core.destinations(), prefs, core.activity_costs(),
                               exclude_poor_season=p.exclude_poor_season, strict_budget=p.strict_budget)
    out = []
    for _, r in ranked.head(p.top_k).iterrows():
        out.append({**core.summary(r), "score": float(r["score"]), "rank": int(r["rank"]),
                    "reasons": list(r["reasons"]), "caveats": list(r["caveats"]),
                    "est_cost_pp": int(r["est_cost_pp"]), "components": core.to_py(r["components"])})
    return {"count": int(len(ranked)), "results": out}


# ------------------------------------------------------------------------------------- budget
class BudgetIn(BaseModel):
    destination_id: str
    travellers: int = Field(2, ge=1, le=50)
    days: int = Field(4, ge=1, le=30)
    tier: Literal["Budget", "Standard", "Comfort"] = "Standard"
    activities: list[str] = []
    buffer_pct: float = Field(0.1, ge=0, le=0.5)


@app.post("/api/budget")
def budget(b: BudgetIn):
    row = _row_or_404(b.destination_id)
    chosen = pick_activities(list(row["activities"]), b.activities) if b.activities else []
    est = estimate_budget(row, b.travellers, b.days, b.tier, chosen, core.activity_costs(), b.buffer_pct)
    tiers = compare_tiers(row, b.travellers, b.days, chosen, core.activity_costs())
    return {"destination": row["name"], "destination_id": row["id"], "travellers": est.travellers,
            "days": est.days, "nights": est.nights, "tier": est.tier, "lines": core.to_py(est.lines),
            "skipped_activities": est.skipped_activities,
            "total": {"low": est.total_low, "mid": est.total_mid, "high": est.total_high},
            "per_person_mid": est.per_person_mid, "per_day_mid": est.per_day_mid,
            "tiers": core.to_py(tiers.to_dict(orient="records")), "disclaimer": C.COST_DISCLAIMER.replace("*", "")}


# ------------------------------------------------------------------------------------- weather
@app.get("/api/weather/{dest_id}")
def weather(dest_id: str, days: int = Query(7, ge=1, le=16)):
    row = _row_or_404(dest_id)
    try:
        fc = fetch_forecast(row["lat"], row["lon"], days, row["elevation_m"])
    except WeatherError as exc:
        raise HTTPException(503, str(exc))
    daily = [{"date": r["date"].date().isoformat(), "code": core.to_py(r["code"]), "summary": r["summary"],
              "icon": r["icon"], "tmax_c": core.to_py(r["tmax_c"]), "tmin_c": core.to_py(r["tmin_c"]),
              "rain_mm": core.to_py(r["rain_mm"]), "rain_prob_pct": core.to_py(r["rain_prob_pct"]),
              "wind_kmh": core.to_py(r["wind_kmh"])} for _, r in fc.iterrows()]
    return {"destination": row["name"], "daily": daily, "alerts": heads_up(fc), "summary": summarise(fc),
            "attribution": "Weather data by Open-Meteo.com (CC BY 4.0)"}


# ------------------------------------------------------------------------------------- itinerary
class ItineraryIn(BaseModel):
    destination_id: str
    days: int = Field(3, ge=1, le=14)
    travellers: int = Field(2, ge=1, le=50)
    traveller_type: str = "Friends"
    budget_pp: float | None = None
    tier: str = "Standard"
    interests: list[str] = []
    month: str | None = None
    pace: Literal["Relaxed", "Balanced", "Packed"] = "Balanced"
    notes: str = Field("", max_length=300)
    use_weather: bool = True


@app.post("/api/itinerary")
def itinerary(it: ItineraryIn):
    row = _row_or_404(it.destination_id)
    dest = core.detail(row)
    wx = None
    if it.use_weather:
        try:
            wx = summarise(fetch_forecast(row["lat"], row["lon"], min(it.days, 16), row["elevation_m"]))
        except WeatherError:
            wx = None
    result = generate_itinerary(dest, it.days, it.travellers, it.traveller_type, it.budget_pp, it.tier,
                                it.interests, it.month or None, it.pace, it.notes,
                                api_key=settings.GEMINI_API_KEY, model=settings.GEMINI_MODEL, weather_summary=wx)
    result.setdefault("source", "gemini")
    return {**core.to_py(result), "markdown": itinerary_to_markdown(result, row["name"]),
            "destination": row["name"], "destination_id": row["id"]}


# ------------------------------------------------------------------------------------- compare / insights / map
@app.get("/api/compare")
def compare(ids: str = Query(..., description="Comma-separated destination ids (2-4)")):
    rows = [_row_or_404(i.strip()) for i in ids.split(",") if i.strip()][:4]
    if len(rows) < 2:
        raise HTTPException(400, "Pick at least two destinations to compare.")
    return {"destinations": [core.detail(r) for r in rows],
            "radar": _fig(charts.fig_radar(core.destinations(), [r["name"] for r in rows]))}


@app.get("/api/insights")
def insights():
    df = core.destinations()
    report = core.meta().get("cleaning_report", {})
    return {
        "stats": {"destinations": int(len(df)), "provinces": int(df["province"].nunique()),
                  "activities": int(len({a for acts in df["activities"] for a in acts})),
                  "median_daily_cost": int(df["daily_cost_pp"].median())},
        "charts": {
            "environment": _fig(charts.fig_env_distribution(df)),
            "province": _fig(charts.fig_province_distribution(df)),
            "cost": _fig(charts.fig_cost_box(df)),
            "season": _fig(charts.fig_season_heatmap(df)),
            "popularity_cost": _fig(charts.fig_popularity_cost(df)),
            "geo": _fig(charts.fig_geo(df)),
        },
        "cleaning_report": core.to_py(report),
    }


@app.get("/api/map")
def map_points():
    df = core.destinations()
    return {"points": [{"id": r["id"], "name": r["name"], "lat": float(r["lat"]), "lon": float(r["lon"]),
                        "environment": r["environment"], "province": r["province"],
                        "budget_category": r["budget_category"], "daily_cost_pp": int(r["daily_cost_pp"]),
                        "accessibility": r["accessibility"]} for _, r in df.iterrows()],
            "env_colors": C.ENV_COLORS}


# ------------------------------------------------------------------------------------- AI agent
class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(..., max_length=4000)


class ChatIn(BaseModel):
    messages: list[ChatMessage] = Field(..., min_length=1, max_length=40)


@app.post("/api/chat")
def chat(body: ChatIn):
    try:
        return agent.chat([m.model_dump() for m in body.messages], settings.GEMINI_API_KEY,
                          settings.GEMINI_MODEL, today=date.today().strftime("%d %b %Y"))
    except agent.AgentError as exc:
        raise HTTPException(502, str(exc))


# ------------------------------------------------------------------------------------- frontend
DIST = C.ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        file = (DIST / path).resolve()
        if path and file.is_file() and DIST.resolve() in file.parents:
            return FileResponse(file)
        return FileResponse(DIST / "index.html")
