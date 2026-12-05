"""Cross-check destination coordinates against the Open-Meteo geocoder (needs internet).

Usage:  python scripts/verify_coordinates.py [--threshold 40]

Rows marked REVIEW are further than --threshold km from the nearest geocoder match for the
place name. Check them on OpenStreetMap, fix `lat`/`lon` in data/raw/destinations_raw.csv, then
rebuild with `python scripts/build_db.py`. NO MATCH just means the geocoder does not know the name.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402

from src.data import load_destinations  # noqa: E402
from src.geo import check_coordinates  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=40.0, help="flag distances above this many km")
    args = ap.parse_args()
    report = check_coordinates(load_destinations(), args.threshold)
    with pd.option_context("display.max_rows", None, "display.width", 200, "display.max_colwidth", 60):
        print(report.to_string(index=False))
    print("\n" + report["status"].value_counts().to_string())


if __name__ == "__main__":
    main()
