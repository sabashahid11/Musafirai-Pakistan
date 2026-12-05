import unittest

from src.budget import compare_tiers, estimate_budget, pick_activities
from tests.helpers import load_clean


class BudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.costs, _, _ = load_clean()
        cls.hunza = cls.df[cls.df["name"].str.startswith("Hunza")].iloc[0]

    def est(self, **kw):
        args = dict(travellers=2, days=4, tier="Standard", activities=["Hiking"], activity_costs=self.costs)
        args.update(kw)
        return estimate_budget(self.hunza, **args)

    def test_manual_calculation(self):
        e = self.est(activities=[])
        # 1 room x 3 nights x 11,000 + food 2x4x3,000 + transport 2x4x1,200
        self.assertEqual(e.total_mid, 33000 + 24000 + 9600)

    def test_low_mid_high_ordering(self):
        e = self.est()
        self.assertLess(e.total_low, e.total_mid)
        self.assertLess(e.total_mid, e.total_high)

    def test_more_days_or_people_costs_more(self):
        self.assertGreater(self.est(days=6).total_mid, self.est(days=4).total_mid)
        self.assertGreater(self.est(travellers=6).total_mid, self.est(travellers=2).total_mid)

    def test_tier_ordering(self):
        b, s, c = (self.est(tier=t).total_mid for t in ["Budget", "Standard", "Comfort"])
        self.assertLess(b, s)
        self.assertLess(s, c)

    def test_rooms_round_up_for_odd_groups(self):
        e3 = self.est(travellers=3, activities=[]).lines[0]["mid"]
        e2 = self.est(travellers=2, activities=[]).lines[0]["mid"]
        self.assertEqual(e3, 2 * e2)

    def test_day_trip_has_no_accommodation(self):
        self.assertEqual(self.est(days=1, activities=[]).lines[0]["mid"], 0)

    def test_per_group_activity_scales_with_vehicles(self):
        e = estimate_budget(self.df[self.df["name"] == "Deosai National Park"].iloc[0], 5, 3, "Standard", ["Jeep Safari"], self.costs)
        jeep = [l for l in e.lines if l["category"] == "Activity: Jeep Safari"][0]
        self.assertEqual(jeep["low"], 2 * 8000)  # 5 people / 4 per vehicle -> 2 vehicles

    def test_unavailable_activity_is_skipped(self):
        e = self.est(activities=["Beach Activities"])
        self.assertEqual(e.skipped_activities, ["Beach Activities"])

    def test_buffer_adds_ten_percent(self):
        base = self.est(activities=[])
        buf = self.est(activities=[], buffer_pct=0.10)
        self.assertAlmostEqual(buf.total_mid, base.total_mid * 1.10, delta=2)

    def test_invalid_tier(self):
        with self.assertRaises(ValueError):
            self.est(tier="Platinum")

    def test_pick_activities(self):
        self.assertEqual(pick_activities(["A", "B", "C"], ["B", "Z"]), ["B"])
        self.assertEqual(pick_activities(["A", "B", "C"], []), ["A", "B"])

    def test_compare_tiers_frame(self):
        t = compare_tiers(self.hunza, 2, 4, ["Hiking"], self.costs)
        self.assertEqual(list(t["Tier"]), ["Budget", "Standard", "Comfort"])
        self.assertTrue(t["Typical (per person)"].is_monotonic_increasing)


if __name__ == "__main__":
    unittest.main()
