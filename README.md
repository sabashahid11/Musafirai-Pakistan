# MusafirAI Pakistan

An AI-powered, personalised travel planner for Pakistan (Data Science Lab project, BS(CS)-6A, Fall 2026).
It ranks 49 curated destinations for *your* trip, estimates the budget, shows live weather and maps,
and includes a **Gemini-powered AI travel agent** that answers from our own data instead of making things up.

**Stack:** React + Vite + Tailwind (frontend) · FastAPI (backend API) · pandas / NumPy / Plotly (data science) ·
SQLite · Google Gemini API · Open-Meteo · Leaflet + OpenStreetMap · Wikipedia/Wikimedia images.

---

## 1. Run it locally (VS Code)

You need **Python 3.11+** and **Node.js 20+** (LTS from nodejs.org).

Open the project folder in VS Code, then open **two terminals** (Terminal → New Terminal, then the **+** button).

**Terminal 1: backend**
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # Windows   (Mac/Linux: cp .env.example .env), then paste your Gemini key into .env
uvicorn api.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

**Terminal 2: frontend**
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173**. The dev server forwards `/api` calls to the backend on port 8000.

> **Gemini key:** free at https://aistudio.google.com/apikey. Without it, the app still works: the
> itinerary uses a template plan and the chat uses a keyword-based recommender (both clearly labelled).

**Tests:** `python -m unittest discover -s tests -t .` (99 tests; Gemini and the weather API are faked).

**Windows tip:** if `activate` says "running scripts is disabled", run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once in PowerShell, then try again.

---

## 2. Deploy (free) on Render

The `Dockerfile` builds the React app and serves it from FastAPI, so the whole site is **one service**.

1. Push the project to a **public GitHub repo** (`.env` is git-ignored; never commit your key).
2. Go to https://render.com → sign in with GitHub → **New → Blueprint** → choose the repo.
   Render reads `render.yaml`.
3. When asked, paste your `GEMINI_API_KEY`. Click **Apply**. The first build takes ~5–8 minutes.
4. Your app is live at `https://musafirai-pakistan.onrender.com` (or similar).

Free Render services **sleep after ~15 minutes idle**; the first visit afterwards takes 30–60 s.
Open the link a minute before your demo.

*Alternative:* host `frontend/` on Vercel (set `VITE_API_URL` to the Render URL) and the API on Render
(set `CORS_ORIGINS` to the Vercel URL).

---

## 3. Features (proposal modules)

| Module | Page | How it works |
|---|---|---|
| A. Destination explorer | `/explore` | Filters (landscape, province, budget, activity, month, access) + sorting over SQLite |
| B. Personalised suggestions | `/plan` | Weighted, explainable content-based recommender (8 factors, tunable weights) |
| C. AI itinerary | `/itinerary` | Gemini, grounded on dataset facts + live weather, JSON output, template fallback |
| **AI travel agent** | `/assistant` | Gemini **function calling**: the model calls our Python tools (see below) |
| D. Budget estimator | `/budget` | Rule-based low/typical/high ranges per comfort tier |
| E. Weather | `/weather` | Open-Meteo 7/16-day forecast, elevation-corrected, plain-language alerts |
| F. Interactive map | `/map` | Leaflet + OpenStreetMap, colour = landscape, size = popularity |
| G. Comparison | `/compare` | Side-by-side table + radar chart for 2–4 destinations |
| EDA / visualisation | `/insights` | Plotly charts from `src/charts.py` + data-cleaning report |

### The AI agent (`api/agent.py`)
Gemini receives the conversation plus six **tool declarations**. Instead of answering from memory, it asks
to call a tool; the backend runs the Python function and sends the result back; this repeats (max 6 steps)
until Gemini writes the final answer.

| Tool | Runs |
|---|---|
| `search_destinations` | filters over the SQLite data |
| `recommend_destinations` | `src/recommender.py` (weighted scoring) |
| `get_destination_details` | full facts for one place |
| `estimate_trip_budget` | `src/budget.py` |
| `get_weather_forecast` | Open-Meteo via `src/weather.py` |
| `find_similar_destinations` | cosine similarity in `src/recommender.py` |

So places, prices and seasons always come from **our data and models**; the LLM only handles language
and reasoning. The UI shows which tools were used under each reply.

---

## 4. Project layout
```
api/            FastAPI app (main.py), AI agent (agent.py), data helpers (core.py), photo titles (images.py)
src/            data science core: cleaning, SQLite, recommender, budget, weather, itinerary, charts
data/raw/       curated CSVs  ·  data/musafirai.db  generated SQLite database
frontend/       React app (src/pages = one file per page, src/components = shared UI)
scripts/        build_db.py (rebuild the DB from CSVs), verify_coordinates.py
tests/          unit tests for the data pipeline, recommender, API and agent
Dockerfile, render.yaml   deployment
```
Rebuild the database after editing the CSVs: `python scripts/build_db.py`.
Change a destination's photo by editing its Wikipedia article title in `api/images.py`.

## 5. Honest limitations
- **Data is hand-curated** (49 destinations), not downloaded from the Kaggle / Open Data Pakistan datasets
  cited in the proposal. Costs, seasons and popularity are estimates; sanity-check them.
- Coordinates are approximate; run `python scripts/verify_coordinates.py` (needs internet) and fix REVIEW rows.
- Photos are Wikipedia lead images; a few may be loosely related to the destination.
- The Colab EDA notebook is not included yet.
