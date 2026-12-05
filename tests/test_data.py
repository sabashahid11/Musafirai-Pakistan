import tempfile
import unittest
from pathlib import Path

from src import config as C
from src.data import build_database, load_activity_costs, load_destinations, load_meta


class DatabaseTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.db"
            report = build_database(db_path=db)
            df = load_destinations(db)
            self.assertEqual(len(df), report["rows_out"])
            self.assertIsInstance(df.iloc[0]["env_tags"], list)
            self.assertIsInstance(df.iloc[0]["best_months"], list)
            self.assertIn("budget_category", df.columns)
            costs = load_activity_costs(db)
            self.assertEqual(set(costs["unit"]), {"per_person", "per_group"})
            meta = load_meta(db)
            self.assertEqual(meta["cleaning_report"]["rows_in"], report["rows_in"])

    def test_missing_database_is_built_on_demand(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "nested" / "auto.db"
            self.assertFalse(db.exists())
            df = load_destinations(db)
            self.assertTrue(db.exists())
            self.assertGreater(len(df), 40)


if __name__ == "__main__":
    unittest.main()
