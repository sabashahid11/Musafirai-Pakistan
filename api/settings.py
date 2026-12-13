"""Runtime settings, read from environment variables (and a local .env file in development)."""
from __future__ import annotations

import os

from dotenv import load_dotenv

from src import config as C

load_dotenv(C.ROOT / ".env")


def get(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or default


GEMINI_API_KEY = get("GEMINI_API_KEY")
GEMINI_MODEL = get("GEMINI_MODEL", C.DEFAULT_GEMINI_MODEL)
OPENTRIPMAP_API_KEY = get("OPENTRIPMAP_API_KEY")
# Comma-separated list of frontend origins allowed to call the API (only needed when the
# frontend is hosted on a different domain, e.g. Vercel). "*" allows any origin.
CORS_ORIGINS = [o.strip() for o in (get("CORS_ORIGINS", "*") or "*").split(",") if o.strip()]
