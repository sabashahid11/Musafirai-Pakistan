"""Central configuration for MusafirAI Pakistan.

Everything that other modules treat as a "constant of the project" lives here:
file paths, controlled vocabularies (so the data, the filters and the
recommender all agree on the same labels) and a few modelling thresholds.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "musafirai.db"
RAW_DESTINATIONS = RAW_DIR / "destinations_raw.csv"
RAW_ACTIVITY_COSTS = RAW_DIR / "activity_costs_raw.csv"

APP_NAME = "MusafirAI Pakistan"
APP_TAGLINE = "Personalised trip planning for Pakistan, built on data."

# ---------------------------------------------------------------- vocabularies
ENVIRONMENTS = ["Mountains", "Lakes", "Beaches", "Forests", "Historical", "Desert", "Cultural"]
ACTIVITIES = [
    "Hiking", "Camping", "Sightseeing", "Photography", "Relaxation", "Boating", "Jeep Safari",
    "Culture & Heritage", "Local Food", "Wildlife", "Stargazing", "Snow Activities", "Beach Activities",
]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PROVINCES = [
    "Gilgit-Baltistan", "Khyber Pakhtunkhwa", "Azad Jammu & Kashmir", "Punjab",
    "Islamabad Capital Territory", "Sindh", "Balochistan",
]
PROVINCE_ALIASES = {
    "gb": "Gilgit-Baltistan", "gilgit baltistan": "Gilgit-Baltistan", "gilgit-baltistan": "Gilgit-Baltistan",
    "kp": "Khyber Pakhtunkhwa", "kpk": "Khyber Pakhtunkhwa", "khyber pakhtunkhwa": "Khyber Pakhtunkhwa",
    "ajk": "Azad Jammu & Kashmir", "azad kashmir": "Azad Jammu & Kashmir",
    "azad jammu & kashmir": "Azad Jammu & Kashmir", "azad jammu and kashmir": "Azad Jammu & Kashmir",
    "punjab": "Punjab", "ict": "Islamabad Capital Territory", "islamabad": "Islamabad Capital Territory",
    "islamabad capital territory": "Islamabad Capital Territory",
    "sindh": "Sindh", "sind": "Sindh", "balochistan": "Balochistan", "baluchistan": "Balochistan",
}
ACCESSIBILITY = ["Easy", "Moderate", "Challenging"]
TRAVELLER_TYPES = ["Students", "Families", "Couples", "Friends", "Solo"]
BUDGET_CATEGORIES = ["Budget", "Moderate", "Premium"]
COMFORT_TIERS = ["Budget", "Standard", "Comfort"]

# Access tolerance options shown in the UI -> max accessibility level (0=Easy, 1=Moderate, 2=Challenging)
ACCESS_TOLERANCE = {
    "Easy access only": 0,
    "Some rough roads or treks are fine": 1,
    "Happy with remote / demanding trips": 2,
}

# ---------------------------------------------------------------- data rules
# Rough bounding box of Pakistan (lat_min, lat_max, lon_min, lon_max); used to catch bad coordinates.
PAKISTAN_BBOX = (23.5, 37.2, 60.8, 77.9)

# Budget category is relative: it is derived from the typical mid-range cost per person per day
# (half a standard room + food + local transport), cut roughly at the terciles of the curated dataset.
BUDGET_CATEGORY_CUTS = (7300, 8500)

# ---------------------------------------------------------------- cost model
COST_LOW_FACTOR = 0.90   # lower bound of the displayed range
COST_HIGH_FACTOR = 1.20  # upper bound (peak season / price drift tends to push prices up, not down)
TIER_FACTORS = {
    #            room column      food  local transport
    "Budget":   ("stay_budget",   0.80, 0.80),
    "Standard": ("stay_mid",      1.00, 1.00),
    "Comfort":  ("stay_comfort",  1.35, 1.30),
}
PEOPLE_PER_ROOM = 2

# ---------------------------------------------------------------- recommender
DEFAULT_WEIGHTS = {
    "environment": 0.22,
    "activities": 0.22,
    "budget": 0.18,
    "season": 0.12,
    "duration": 0.07,
    "traveller": 0.07,
    "discovery": 0.07,
    "access": 0.05,
}
WEIGHT_LABELS = {
    "environment": "Landscape / environment",
    "activities": "Activities",
    "budget": "Budget fit",
    "season": "Season fit",
    "duration": "Trip length fit",
    "traveller": "Suits my travel group",
    "discovery": "Popular vs hidden gem",
    "access": "Ease of access",
}

# Colours used consistently across charts and the map
ENV_COLORS = {
    "Mountains": "#2F6690",
    "Lakes": "#3A9BDC",
    "Beaches": "#F2A541",
    "Forests": "#2E8B57",
    "Historical": "#9B5DE5",
    "Desert": "#C1440E",
    "Cultural": "#D81E5B",
}

# ---------------------------------------------------------------- external services
GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
OPENTRIPMAP_URL = "https://api.opentripmap.com/0.1/en/places/radius"

COST_DISCLAIMER = (
    "Costs are approximate planning ranges built from curated estimates. They are not live prices "
    "and exclude travel *to* the destination (flights, fuel, intercity buses)."
)
SAFETY_DISCLAIMER = (
    "Road, weather and security conditions in Pakistan can change quickly. Always check current "
    "advisories and local conditions before you travel."
)
