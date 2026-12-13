"""MusafirAI travel agent: a Gemini chat assistant that uses *tools* over our own data.

How it works (function calling / "tool use")
---------------------------------------------
1. The user's chat history is sent to Gemini together with a list of tool declarations
   (search destinations, recommend, budget, weather, details, similar places).
2. Instead of answering from its own memory, Gemini replies with a ``functionCall``.
3. We run that function in Python against our SQLite dataset / Open-Meteo and send the
   result back as a ``functionResponse``.
4. Steps 2-3 repeat (max ``MAX_STEPS`` times) until Gemini writes a final text answer.

Why: prices, seasons and destinations come from our curated data and the rule-based
estimators, so the model cannot invent them. The agent only does the language part:
understanding the request, choosing tools and explaining the results.

Without a GEMINI_API_KEY the endpoint falls back to a keyword-based recommender so the
chat still returns something useful (clearly labelled).
"""
from __future__ import annotations

import json
import re
import time

import requests

from src import config as C
from src.budget import estimate_budget, pick_activities
from src.recommender import Preferences, rank_destinations, similar_destinations
from src.weather import WeatherError, fetch_forecast, heads_up, summarise

from . import core

MAX_STEPS = 6
MAX_HISTORY = 12
MAX_MESSAGE_CHARS = 2000

SYSTEM_PROMPT = f"""You are MusafirAI, a friendly and careful travel-planning assistant for trips inside Pakistan.

RULES
- Only recommend destinations returned by your tools. Never invent places, prices, hotels, permits or opening hours.
- All costs must come from the estimate_trip_budget or recommend_destinations tools, in PKR, and are approximate.
  They exclude travel *to* the destination.
- Use tools whenever the user asks about destinations, costs, weather, seasons or trip plans. Call several tools if needed
  (e.g. recommend, then budget for the top pick). If the user is vague, make sensible assumptions and say what you assumed.
- When you write an itinerary, first call get_destination_details and use only its attractions and activities.
- Mention relevant safety/access cautions from the data (road closures, altitude, season).
- Always use each destination's exact name as returned by the tools.
- Be concise: short paragraphs or bullet lists in Markdown, no tables wider than 4 columns.
- If asked about something unrelated to travel in Pakistan, politely steer back to trip planning.
- Today's date is {{today}}. Months use 3-letter codes: {", ".join(C.MONTHS)}.
"""

_S = {"type": "STRING"}
_I = {"type": "INTEGER"}


def _enum(values):
    return {"type": "STRING", "enum": list(values)}


def _arr(values):
    return {"type": "ARRAY", "items": _enum(values)}


TOOLS = [
    {"name": "search_destinations",
     "description": "Search/filter the MusafirAI destination database. Returns short summaries.",
     "parameters": {"type": "OBJECT", "properties": {
         "query": {**_S, "description": "Free-text keywords, e.g. 'lake', 'Hunza', 'fort'"},
         "environment": _enum(C.ENVIRONMENTS), "province": _enum(C.PROVINCES),
         "activity": _enum(C.ACTIVITIES), "good_month": {**_enum(C.MONTHS), "description": "Only places at their best this month"},
         "budget_category": _enum(C.BUDGET_CATEGORIES),
         "max_results": {**_I, "description": "Default 6"}}}},
    {"name": "recommend_destinations",
     "description": "Rank destinations for a traveller's preferences with the explainable recommender. "
                    "Returns top matches with a 0-100 match score, reasons, caveats and estimated cost per person.",
     "parameters": {"type": "OBJECT", "properties": {
         "environments": _arr(C.ENVIRONMENTS), "activities": _arr(C.ACTIVITIES),
         "budget_per_person_pkr": {**_I, "description": "Whole-trip budget per person, excluding travel to the destination"},
         "days": _I, "travellers": _I, "month": _enum(C.MONTHS),
         "traveller_type": _enum(C.TRAVELLER_TYPES), "comfort": _enum(C.COMFORT_TIERS),
         "hidden_gems": {"type": "BOOLEAN", "description": "Prefer less-visited places"},
         "access": {**_enum(["easy", "moderate", "any"]), "description": "How rough a journey is acceptable"},
         "top_k": {**_I, "description": "Default 5"}}}},
    {"name": "get_destination_details",
     "description": "Full facts for one destination: attractions, activities, best/poor months, access notes, costs.",
     "parameters": {"type": "OBJECT", "properties": {"name": {**_S, "description": "Destination name"}},
                    "required": ["name"]}},
    {"name": "estimate_trip_budget",
     "description": "Approximate trip cost (PKR) for a destination with a line-by-line breakdown.",
     "parameters": {"type": "OBJECT", "properties": {
         "name": _S, "travellers": _I, "days": _I, "comfort": _enum(C.COMFORT_TIERS),
         "activities": _arr(C.ACTIVITIES)}, "required": ["name"]}},
    {"name": "get_weather_forecast",
     "description": "Live daily weather forecast (Open-Meteo) for a destination, up to 16 days, with plain-language alerts.",
     "parameters": {"type": "OBJECT", "properties": {"name": _S, "days": _I}, "required": ["name"]}},
    {"name": "find_similar_destinations",
     "description": "Destinations most similar to a given one (cosine similarity), optionally favouring quieter places.",
     "parameters": {"type": "OBJECT", "properties": {"name": _S, "quieter": {"type": "BOOLEAN"}, "k": _I},
                    "required": ["name"]}},
]


class AgentError(RuntimeError):
    pass


# ------------------------------------------------------------------------------------- tools
def _short(row, **extra) -> dict:
    return {"name": row["name"], "id": row["id"], "province": row["province"], "environment": row["environment"],
            "accessibility": row["accessibility"], "best_months": list(row["best_months"]),
            "typical_cost_per_person_per_day_pkr": int(row["daily_cost_pp"]),
            "suggested_days": f"{int(row['min_days'])}-{int(row['ideal_days'])}",
            "description": row["description"], **extra}


def _not_found(name):
    return {"error": f"No destination matching '{name}'. Use search_destinations to find valid names."}


def _clamp(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def tool_search_destinations(touched: list, query=None, environment=None, province=None, activity=None,
                             good_month=None, budget_category=None, max_results=6):
    df = core.filter_destinations(q=query, environment=environment, province=province, budget=budget_category,
                                  activity=activity, month=good_month)
    df = core.sort_destinations(df, "popular").head(_clamp(max_results, 1, 10, 6))
    touched.extend(df["id"].tolist())
    return {"count": int(len(df)), "results": [_short(r) for _, r in df.iterrows()]}


def tool_recommend_destinations(touched: list, environments=None, activities=None, budget_per_person_pkr=None,
                                days=None, travellers=None, month=None, traveller_type=None, comfort=None,
                                hidden_gems=None, access=None, top_k=5):
    p = Preferences(environments=list(environments or []), activities=list(activities or []),
                    budget_pp=float(budget_per_person_pkr or 40000), days=_clamp(days, 1, 21, 4),
                    travellers=_clamp(travellers, 1, 30, 2), month=month,
                    traveller_type=traveller_type or "Friends", tier=comfort or "Standard",
                    discovery=0.8 if hidden_gems else 0.5,
                    access_tolerance={"easy": 0, "moderate": 1, "any": 2}.get(access or "moderate", 1))
    ranked = rank_destinations(core.destinations(), p, core.activity_costs()).head(_clamp(top_k, 1, 8, 5))
    touched.extend(ranked["id"].tolist())
    return {"assumptions": {"budget_per_person_pkr": int(p.budget_pp), "days": p.days, "travellers": p.travellers,
                            "comfort": p.tier, "month": p.month or "flexible"},
            "results": [_short(r, match_score=float(r["score"]), reasons=list(r["reasons"]),
                               caveats=list(r["caveats"]), estimated_cost_per_person_pkr=int(r["est_cost_pp"]))
                        for _, r in ranked.iterrows()]}


def tool_get_destination_details(touched: list, name):
    row = core.resolve(name)
    if row is None:
        return _not_found(name)
    touched.append(row["id"])
    d = _short(row)
    d.update({"region": row["region"], "attractions": list(row["attractions"]), "activities": list(row["activities"]),
              "poor_months": list(row["poor_months"]), "suits": list(row["suits"]),
              "elevation_m": int(row["elevation_m"]), "travel_note": row["travel_note"],
              "popularity_1_to_5": int(row["popularity"])})
    return d


def tool_estimate_trip_budget(touched: list, name, travellers=2, days=None, comfort="Standard", activities=None):
    row = core.resolve(name)
    if row is None:
        return _not_found(name)
    touched.append(row["id"])
    days = _clamp(days, 1, 30, int(row["ideal_days"]))
    chosen = pick_activities(list(row["activities"]), list(activities or []))
    est = estimate_budget(row, _clamp(travellers, 1, 30, 2), days, comfort or "Standard", chosen, core.activity_costs())
    return {"destination": row["name"], "travellers": est.travellers, "days": est.days, "comfort": est.tier,
            "total_range_pkr": [est.total_low, est.total_high], "total_typical_pkr": est.total_mid,
            "per_person_typical_pkr": est.per_person_mid,
            "breakdown": [{"item": l["category"], "typical_pkr": l["mid"]} for l in est.lines],
            "note": "Approximate; excludes travel to the destination."}


def tool_get_weather_forecast(touched: list, name, days=7):
    row = core.resolve(name)
    if row is None:
        return _not_found(name)
    touched.append(row["id"])
    try:
        fc = fetch_forecast(row["lat"], row["lon"], _clamp(days, 1, 16, 7), row["elevation_m"])
    except WeatherError as exc:
        return {"error": str(exc)}
    return {"destination": row["name"], "summary": summarise(fc), "alerts": heads_up(fc),
            "daily": [{"date": r["date"].strftime("%a %d %b"), "conditions": r["summary"],
                       "high_c": core.to_py(r["tmax_c"]), "low_c": core.to_py(r["tmin_c"]),
                       "rain_mm": core.to_py(r["rain_mm"])} for _, r in fc.iterrows()]}


def tool_find_similar_destinations(touched: list, name, quieter=False, k=4):
    row = core.resolve(name)
    if row is None:
        return _not_found(name)
    sim = similar_destinations(core.destinations(), row["name"], k=_clamp(k, 1, 8, 4), prefer_offbeat=bool(quieter))
    touched.extend(sim["id"].tolist())
    return {"similar_to": row["name"],
            "results": [_short(r, similarity=float(r["similarity"])) for _, r in sim.iterrows()]}


TOOL_FUNCS = {
    "search_destinations": tool_search_destinations,
    "recommend_destinations": tool_recommend_destinations,
    "get_destination_details": tool_get_destination_details,
    "estimate_trip_budget": tool_estimate_trip_budget,
    "get_weather_forecast": tool_get_weather_forecast,
    "find_similar_destinations": tool_find_similar_destinations,
}


def run_tool(name: str, args: dict, touched: list) -> dict:
    func = TOOL_FUNCS.get(name)
    if func is None:
        return {"error": f"Unknown tool {name}"}
    try:
        return core.to_py(func(touched, **(args or {})))
    except TypeError as exc:  # unexpected argument names from the model
        return {"error": f"Bad arguments for {name}: {exc}"}
    except Exception as exc:  # never crash the chat because one tool failed
        return {"error": f"{name} failed: {exc.__class__.__name__}"}


# ------------------------------------------------------------------------------------- gemini
def _clean(text: str) -> str:
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", str(text or ""))[:MAX_MESSAGE_CHARS]


def _post(body: dict, api_key: str, model: str, session=None, sleep=time.sleep, retries: int = 2) -> dict:
    url = C.GEMINI_ENDPOINT.format(model=model)
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    http = session or requests
    last = "unknown error"
    for attempt in range(retries + 1):
        try:
            resp = http.post(url, headers=headers, json=body, timeout=60)
        except requests.RequestException as exc:
            last = f"network error ({exc.__class__.__name__})"
        else:
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (400, 401, 403):
                raise AgentError("Gemini rejected the request. Check GEMINI_API_KEY and GEMINI_MODEL.")
            if resp.status_code == 404:
                raise AgentError(f"Gemini model '{model}' was not found. Set GEMINI_MODEL to a current model.")
            last = "rate limit reached, try again in a minute" if resp.status_code == 429 else f"service error {resp.status_code}"
        if attempt < retries:
            sleep(2 ** attempt * 2)
    raise AgentError(f"Gemini is unavailable right now: {last}.")


def chat(messages: list[dict], api_key: str | None, model: str = C.DEFAULT_GEMINI_MODEL,
         today: str = "", session=None, sleep=time.sleep) -> dict:
    """Run the agent loop. ``messages`` = [{"role": "user"|"assistant", "text": str}, ...]."""
    history = [m for m in messages if m.get("text")][-MAX_HISTORY:]
    if not history or history[-1].get("role") != "user":
        raise AgentError("The last message must come from the user.")
    if not api_key:
        return offline_reply(history[-1]["text"])

    contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": _clean(m["text"])}]}
                for m in history]
    body = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT.replace("{today}", today or "unknown")}]},
        "tools": [{"functionDeclarations": TOOLS}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 4096},
        "contents": contents,
    }
    touched: list[str] = []
    used: list[str] = []
    for _ in range(MAX_STEPS):
        data = _post(body, api_key, model, session=session, sleep=sleep)
        if data.get("promptFeedback", {}).get("blockReason"):
            raise AgentError("Gemini declined this request.")
        try:
            content = data["candidates"][0]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise AgentError("Gemini returned an empty response.") from exc
        parts = content.get("parts") or []
        calls = [p["functionCall"] for p in parts if isinstance(p, dict) and "functionCall" in p]
        if not calls:
            text = "".join(p.get("text", "") for p in parts if isinstance(p, dict) and not p.get("thought")).strip()
            if not text:
                raise AgentError("Gemini returned an empty response.")
            return {"reply": text, "destinations": _cards(text, touched), "tools_used": used, "source": "gemini"}
        contents.append(content)  # keep the model turn exactly as returned (incl. thought signatures)
        responses = []
        for call in calls:
            name = call.get("name", "")
            used.append(name)
            result = run_tool(name, call.get("args") or {}, touched)
            responses.append({"functionResponse": {"name": name, "response": {"result": result}}})
        contents.append({"role": "user", "parts": responses})
    raise AgentError("The assistant took too many steps. Try a more specific question.")


def _key_names(name: str) -> list[str]:
    """Short forms of a destination name that might appear in the reply ("Skardu & Shangrila" -> "Skardu")."""
    first = re.split(r"[&:,(]| and ", name)[0].strip()
    return [n for n in {name, first} if len(n) >= 4]


def _cards(text: str, touched: list[str], limit: int = 6) -> list[dict]:
    """Destination cards to show under the reply: ones the tools returned AND the reply mentions."""
    low = text.lower()
    seen, out = set(), []
    for dest_id in touched:
        if dest_id in seen:
            continue
        seen.add(dest_id)
        row = core.get_row(dest_id)
        if row is not None and any(n.lower() in low for n in _key_names(row["name"])):
            out.append(core.summary(row))
        if len(out) >= limit:
            break
    return out


# ------------------------------------------------------------------------------------- offline
def offline_reply(text: str) -> dict:
    """Keyword recommender used when no Gemini key is configured."""
    low = text.lower()
    envs = [e for e in C.ENVIRONMENTS if e.lower().rstrip("s") in low]
    acts = [a for a in C.ACTIVITIES if a.lower().split()[0] in low]
    month = next((m for m in C.MONTHS if re.search(rf"\b{m.lower()}", low)), None)
    days_m = re.search(r"(\d+)\s*(?:day|din)", low)
    plain = low.replace(",", "")
    k_m = re.search(r"\b(\d{1,4})\s*k\b", plain)
    big_m = re.search(r"\b(\d{4,7})\b", plain)
    budget = int(k_m.group(1)) * 1000 if k_m else (int(big_m.group(1)) if big_m else None)
    p = Preferences(environments=envs, activities=acts, month=month,
                    days=int(days_m.group(1)) if days_m else 4, budget_pp=float(budget or 40000))
    ranked = rank_destinations(core.destinations(), p, core.activity_costs()).head(3)
    lines = ["**AI assistant is offline** (no `GEMINI_API_KEY` configured), so here are matches from the "
             "keyword-based recommender instead:", ""]
    for _, r in ranked.iterrows():
        why = "; ".join(r["reasons"][:2]) or r["description"]
        lines.append(f"- **{r['name']}** ({r['province']}): {why}.")
    lines += ["", "Add a Gemini API key to chat in natural language, compare options and get full trip plans."]
    return {"reply": "\n".join(lines), "destinations": [core.summary(r) for _, r in ranked.iterrows()],
            "tools_used": ["recommend_destinations"], "source": "offline"}


def describe_tools() -> list[dict]:
    return json.loads(json.dumps([{"name": t["name"], "description": t["description"]} for t in TOOLS]))
