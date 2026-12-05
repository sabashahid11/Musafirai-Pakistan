# MusafirAI Pakistan

A personalised trip-planning tool for Pakistan (Data Science course project). Instead of a generic
travel guide, it ranks Pakistani destinations for *your* trip (group, month, budget, interests, how
adventurous you are) and explains why each one fits.

## Run it
```bash
pip install -r requirements.txt
python scripts/build_db.py          # optional: rebuilds data/musafirai.db from data/raw/*.csv
streamlit run app.py
```
Optional API keys (copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`):
`GEMINI_API_KEY` for AI itineraries (without it, a template plan is used) and `OPENTRIPMAP_API_KEY`
for extra map attractions. Weather (Open-Meteo) needs no key.

## Pages (proposal modules)
Personalised Suggestions · Destination Explorer · AI Itinerary (Gemini) · Budget Estimator ·
Weather (Open-Meteo) · Interactive Map (Folium/OSM) · Compare · Data Insights (Plotly).

## Project layout
- `app.py`, `views/` : Streamlit app and pages
- `src/` : cleaning, SQLite layer, recommender, budget, weather, itinerary, charts, map
- `data/raw/` : curated CSVs; `data/musafirai.db` : generated SQLite database
- `scripts/` : `build_db.py`, `verify_coordinates.py` (needs internet)
- `tests/` : `python -m unittest discover -s tests -t .`

## How the recommender works
Weighted content-based matching on 8 factors (landscape, activities, budget, season, trip length,
travel group, popular-vs-hidden-gem, access). Unspecified factors are ignored. Every result shows
reasons and warnings. Cosine similarity powers "similar but quieter" suggestions.

## Honest limitations
- **Data is hand-curated** (49 destinations), not downloaded from Kaggle/Open Data Pakistan. Costs,
  seasons and popularity are estimates. Review and sanity-check them before submitting.
- Coordinates are approximate: run `python scripts/verify_coordinates.py` and fix any REVIEW rows.
- The Streamlit UI was **not run in a real browser** while building (no Streamlit in the build
  sandbox). The logic is tested (87 tests); expect small UI fixes on first run.
- Tested on pandas 3.0 only.
- Not yet included: the Colab EDA notebook.
