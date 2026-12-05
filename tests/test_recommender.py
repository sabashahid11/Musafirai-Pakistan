import unittest

from src.recommender import Preferences, feature_matrix, rank_destinations, score_destination, similar_destinations
from tests.helpers import load_clean


class RecommenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.costs, _, _ = load_clean()

    def rank(self, **kw):
        return rank_destinations(self.df, Preferences(**kw), self.costs)

    def test_scores_are_bounded_and_sorted(self):
        r = self.rank(environments=["Mountains"], activities=["Hiking"])
        self.assertTrue(r["score"].between(0, 100).all())
        self.assertTrue(r["score"].is_monotonic_decreasing)
        self.assertEqual(len(r), len(self.df))

    def test_beach_lover_gets_beaches(self):
        top = self.rank(environments=["Beaches"], activities=["Beach Activities"], days=2, budget_pp=40000)["environment"].head(4)
        self.assertGreaterEqual((top == "Beaches").sum(), 3)

    def test_history_lover_gets_historical(self):
        top = self.rank(environments=["Historical"], activities=["Culture & Heritage"], days=3)["environment"].head(5)
        self.assertGreaterEqual((top == "Historical").sum(), 4)

    def test_season_penalises_closed_months(self):
        deosai_jan = self.rank(environments=["Mountains"], month="Jan").set_index("name").loc["Deosai National Park"]
        deosai_aug = self.rank(environments=["Mountains"], month="Aug").set_index("name").loc["Deosai National Park"]
        self.assertLess(deosai_jan["score"], deosai_aug["score"])
        self.assertTrue(any("difficult or closed" in c for c in deosai_jan["caveats"]))
        self.assertTrue(any("best months" in r for r in deosai_aug["reasons"]))

    def test_exclude_poor_season_filter(self):
        r = rank_destinations(self.df, Preferences(month="Jan"), self.costs, exclude_poor_season=True)
        self.assertFalse(r["poor_months"].map(lambda m: "Jan" in m).any())
        self.assertLess(len(r), len(self.df))

    def test_lower_budget_prefers_cheaper_places(self):
        tight = self.rank(budget_pp=12000, days=3)
        top_cost = tight.head(5)["est_cost_pp"].mean()
        self.assertLess(top_cost, tight["est_cost_pp"].mean())

    def test_over_budget_caveat_text(self):
        r = self.rank(budget_pp=5000, days=5).iloc[0]
        self.assertTrue(any("over budget" in c for c in r["caveats"]))

    def test_strict_budget_filter(self):
        r = rank_destinations(self.df, Preferences(budget_pp=15000, days=3), self.costs, strict_budget=True)
        self.assertTrue((r["est_cost_pp"] <= 1.25 * 15000).all())

    def test_hidden_gem_slider_changes_ranking(self):
        pop = self.rank(discovery=0.0, environments=["Mountains"]).head(5)["popularity"].mean()
        gem = self.rank(discovery=1.0, environments=["Mountains"]).head(5)["popularity"].mean()
        self.assertGreater(pop, gem)

    def test_access_tolerance_penalises_hard_places(self):
        easy = self.rank(access_tolerance=0, environments=["Mountains"]).head(8)["accessibility_level"].mean()
        bold = self.rank(access_tolerance=2, environments=["Mountains"]).head(8)["accessibility_level"].mean()
        self.assertLess(easy, bold)

    def test_unspecified_components_are_ignored(self):
        row = self.df.iloc[0]
        res = score_destination(row, Preferences(), self.costs)
        self.assertNotIn("environment", res["components"])
        self.assertNotIn("season", res["components"])
        self.assertIn("budget", res["components"])

    def test_custom_weights_shift_scores(self):
        base = self.rank(environments=["Beaches"], budget_pp=10000, days=3)
        heavy_env = rank_destinations(self.df, Preferences(environments=["Beaches"], budget_pp=10000, days=3,
                                                          weights={"environment": 1.0, "budget": 0.0}), self.costs)
        self.assertGreaterEqual(heavy_env.iloc[0]["score"], base.iloc[0]["score"])
        self.assertEqual(heavy_env.iloc[0]["environment"], "Beaches")

    def test_every_result_has_explanations_lists(self):
        r = self.rank(environments=["Lakes"], activities=["Boating"])
        self.assertTrue(r["reasons"].map(lambda x: isinstance(x, list)).all())
        self.assertTrue(r["caveats"].map(lambda x: isinstance(x, list)).all())


class SimilarityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, _, _, _ = load_clean()

    def test_feature_matrix_shape(self):
        X, names = feature_matrix(self.df)
        self.assertEqual(X.shape, (len(self.df), len(names)))
        self.assertFalse(((X < 0) | (X > 1.0001)).any())

    def test_similar_excludes_self_and_is_sorted(self):
        out = similar_destinations(self.df, "Hunza Valley (Karimabad)", k=5)
        self.assertNotIn("Hunza Valley (Karimabad)", out["name"].tolist())
        self.assertTrue(out["similarity"].is_monotonic_decreasing)
        self.assertIn("Shigar Valley", out["name"].head(3).tolist())

    def test_offbeat_preference_reduces_popularity(self):
        plain = similar_destinations(self.df, "Naran & Kaghan Valley", k=5)["popularity"].mean()
        quiet = similar_destinations(self.df, "Naran & Kaghan Valley", k=5, prefer_offbeat=True)["popularity"].mean()
        self.assertLessEqual(quiet, plain)

    def test_unknown_name(self):
        with self.assertRaises(KeyError):
            similar_destinations(self.df, "Atlantis")


if __name__ == "__main__":
    unittest.main()
