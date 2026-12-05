import unittest

import numpy as np
import pandas as pd

from src.cleaning import budget_category, clean_destinations, slugify, split_list
from tests.helpers import load_clean


def messy_row(**overrides):
    row = {
        "name": "  Test   Valley ", "province": "kpk", "region": "X", "environment": "mountains",
        "env_tags": "mountains|LAKES|swamps", "activities": "hiking|Camping|bungee", "attractions": "A|B",
        "description": "d", "lat": 35.0, "lon": 72.0, "elevation_m": 2000, "popularity": 9,
        "accessibility": "moderate", "best_months": "June|jul|Foo", "poor_months": "Jul|Dec", "min_days": 5,
        "ideal_days": 2, "suits": "students|Aliens", "stay_budget": 1000, "stay_mid": 2000, "stay_comfort": 3000,
        "food_pp": 500, "transport_pp": 300, "travel_note": "", "geo_query": "",
    }
    row.update(overrides)
    return row


class CleaningTests(unittest.TestCase):
    def test_slugify_and_split(self):
        self.assertEqual(slugify("Hunza Valley (Karimabad)"), "hunza-valley-karimabad")
        self.assertEqual(split_list("a| b ||c"), ["a", "b", "c"])
        self.assertEqual(split_list(np.nan), [])
        self.assertEqual(split_list(""), [])

    def test_budget_category_cuts(self):
        self.assertEqual(budget_category(5000), "Budget")
        self.assertEqual(budget_category(8000), "Moderate")
        self.assertEqual(budget_category(20000), "Premium")

    def test_normalises_messy_row(self):
        df, report = clean_destinations(pd.DataFrame([messy_row()]))
        r = df.iloc[0]
        self.assertEqual(r["name"], "Test Valley")
        self.assertEqual(r["province"], "Khyber Pakhtunkhwa")
        self.assertEqual(r["env_tags"], ["Mountains", "Lakes"])
        self.assertEqual(r["activities"], ["Hiking", "Camping"])
        self.assertEqual(r["suits"], ["Students"])
        self.assertEqual(r["best_months"], ["Jun", "Jul"])
        self.assertEqual(r["poor_months"], ["Dec"])          # Jul removed: it overlaps best months
        self.assertEqual(r["popularity"], 5)                  # clipped to 1..5
        self.assertEqual((r["min_days"], r["ideal_days"]), (5, 5))
        self.assertEqual(r["accessibility"], "Moderate")
        self.assertIn("activities", report["unknown_labels_removed"])
        self.assertIn("Test Valley", report["month_overlaps_fixed"])

    def test_drops_bad_rows_and_duplicates(self):
        rows = [messy_row(name="Good"), messy_row(name="good"),               # duplicate (case-insensitive)
                messy_row(name="Bad coords", lat=51.5, lon=-0.12),          # London
                messy_row(name="Bad province", province="Atlantis")]
        df, report = clean_destinations(pd.DataFrame(rows))
        self.assertEqual(df["name"].tolist(), ["Good"])
        self.assertEqual(report["duplicates_removed"], ["good"])
        reasons = {d["name"]: d["reason"] for d in report["rows_dropped"]}
        self.assertIn("outside Pakistan", reasons["Bad coords"])
        self.assertIn("province", reasons["Bad province"])

    def test_imputes_missing_costs_from_province_median(self):
        rows = [messy_row(name="A", food_pp=400), messy_row(name="B", food_pp=600), messy_row(name="C", food_pp=np.nan)]
        df, report = clean_destinations(pd.DataFrame(rows))
        self.assertEqual(int(df.loc[df["name"] == "C", "food_pp"].iloc[0]), 500)
        self.assertEqual(report["values_imputed"]["food_pp"], 1)

    def test_missing_required_columns_raises(self):
        with self.assertRaises(ValueError):
            clean_destinations(pd.DataFrame([{"name": "x"}]))

    def test_cleaning_is_idempotent_on_real_data(self):
        df, _, _, raw = load_clean()
        again = raw.copy()
        df2, _ = clean_destinations(again)
        self.assertEqual(df["id"].tolist(), df2["id"].tolist())
        self.assertEqual(df["daily_cost_pp"].tolist(), df2["daily_cost_pp"].tolist())


if __name__ == "__main__":
    unittest.main()
