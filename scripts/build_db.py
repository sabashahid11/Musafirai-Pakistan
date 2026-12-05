"""Clean the raw CSVs and (re)build data/musafirai.db.

Usage:  python scripts/build_db.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import config as C  # noqa: E402
from src.data import build_database, load_destinations  # noqa: E402


def main() -> None:
    report = build_database()
    df = load_destinations()
    print(f"Database written to {C.DB_PATH}")
    print(f"  rows in : {report['rows_in']}")
    print(f"  rows out: {report['rows_out']}")
    for key in ("duplicates_removed", "rows_dropped", "unknown_labels_removed", "values_imputed",
                "month_overlaps_fixed", "day_ranges_fixed"):
        if report[key]:
            print(f"  {key}: {json.dumps(report[key])}")
    print("\nBudget category counts:\n", df["budget_category"].value_counts().to_string())


if __name__ == "__main__":
    main()
