"""Sanity checks on the curated dataset itself (catches typos before they reach the app)."""
import unittest

from tests.helpers import C, load_clean


class DatasetIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.costs, cls.report, cls.raw = load_clean()

    def test_nothing_dropped_or_fixed_silently(self):
        self.assertEqual(self.report["rows_in"], self.report["rows_out"])
        self.assertEqual(self.report["rows_dropped"], [])
        self.assertEqual(self.report["unknown_labels_removed"], {})
        self.assertEqual(self.report["duplicates_removed"], [])
        self.assertEqual(self.report["month_overlaps_fixed"], [])

    def test_unique_ids_and_names(self):
        self.assertTrue(self.df["id"].is_unique)
        self.assertTrue(self.df["name"].is_unique)

    def test_coordinates_inside_pakistan(self):
        lat_min, lat_max, lon_min, lon_max = C.PAKISTAN_BBOX
        self.assertTrue(self.df["lat"].between(lat_min, lat_max).all())
        self.assertTrue(self.df["lon"].between(lon_min, lon_max).all())

    def test_province_matches_rough_location(self):
        # Spot checks that catch swapped lat/lon or wrong province labels.
        north = self.df[self.df["province"] == "Gilgit-Baltistan"]
        self.assertTrue((north["lat"] > 34.5).all())
        south = self.df[self.df["province"] == "Sindh"]
        self.assertTrue((south["lat"] < 28.5).all())

    def test_every_vocabulary_value_is_used_or_valid(self):
        for env in self.df["env_tags"]:
            self.assertTrue(set(env) <= set(C.ENVIRONMENTS))
        for acts in self.df["activities"]:
            self.assertTrue(acts and set(acts) <= set(C.ACTIVITIES))
        self.assertTrue(set(self.df["environment"]) <= set(C.ENVIRONMENTS))

    def test_primary_environment_is_first_tag(self):
        self.assertTrue(all(t[0] == e for t, e in zip(self.df["env_tags"], self.df["environment"])))

    def test_costs_increase_with_comfort_tier(self):
        self.assertTrue((self.df["stay_budget"] < self.df["stay_mid"]).all())
        self.assertTrue((self.df["stay_mid"] < self.df["stay_comfort"]).all())
        self.assertTrue((self.df[["food_pp", "transport_pp"]] > 0).all().all())

    def test_best_and_poor_months_are_disjoint_and_best_not_empty(self):
        for best, poor in zip(self.df["best_months"], self.df["poor_months"]):
            self.assertTrue(best)
            self.assertFalse(set(best) & set(poor))

    def test_day_ranges(self):
        self.assertTrue((self.df["min_days"] >= 1).all())
        self.assertTrue((self.df["ideal_days"] >= self.df["min_days"]).all())

    def test_popularity_and_offbeat_ranges(self):
        self.assertTrue(self.df["popularity"].between(1, 5).all())
        self.assertTrue(self.df["offbeat_score"].between(0, 1).all())

    def test_all_provinces_and_budget_categories_present(self):
        self.assertEqual(set(self.df["province"]), set(C.PROVINCES))
        self.assertEqual(set(self.df["budget_category"]), set(C.BUDGET_CATEGORIES))

    def test_every_offered_activity_has_a_cost(self):
        offered = {a for acts in self.df["activities"] for a in acts}
        self.assertTrue(offered <= set(self.costs["activity"]))


if __name__ == "__main__":
    unittest.main()
