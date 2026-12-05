import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from src.cleaning import clean_activity_costs, clean_destinations  # noqa: E402
from src import config as C  # noqa: E402


def load_clean():
    raw = pd.read_csv(C.RAW_DESTINATIONS)
    clean, report = clean_destinations(raw)
    costs = clean_activity_costs(pd.read_csv(C.RAW_ACTIVITY_COSTS))
    return clean, costs, report, raw
