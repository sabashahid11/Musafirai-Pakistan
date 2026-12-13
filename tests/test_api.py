"""Tests for the FastAPI backend and the AI agent loop (Gemini is faked, so no key or internet needed)."""
import unittest
from unittest import mock

from tests import helpers  # noqa: F401  (puts the project root on sys.path)

from fastapi.testclient import TestClient

from api import agent, settings
from api.main import app


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload, self.status_code = payload, status

    def json(self):
        return self._payload


class FakeGemini:
    """Returns the queued responses in order and records each request body."""

    def __init__(self, *payloads):
        self.payloads, self.bodies = list(payloads), []

    def post(self, url, headers=None, json=None, timeout=None):
        self.bodies.append(json)
        return FakeResponse(self.payloads.pop(0))


def call(name, args):
    return {"candidates": [{"content": {"role": "model", "parts": [{"functionCall": {"name": name, "args": args}}]}}]}


def text(t):
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": t}]}}]}


class TestApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_and_meta(self):
        self.assertEqual(self.client.get("/api/health").json()["status"], "ok")
        meta = self.client.get("/api/meta").json()
        self.assertIn("Lakes", meta["environments"])
        self.assertEqual(meta["destination_count"], 49)

    def test_destinations_filter_and_sort(self):
        res = self.client.get("/api/destinations", params={"environment": "Lakes", "sort": "price_asc"}).json()
        self.assertGreater(res["count"], 0)
        costs = [d["daily_cost_pp"] for d in res["results"]]
        self.assertEqual(costs, sorted(costs))
        self.assertTrue(all("Lakes" in d["env_tags"] for d in res["results"]))

    def test_destination_detail_and_404(self):
        d = self.client.get("/api/destinations/murree").json()
        self.assertEqual(d["name"], "Murree")
        self.assertEqual(len(d["similar"]), 4)
        self.assertEqual(self.client.get("/api/destinations/nowhere").status_code, 404)

    def test_recommend(self):
        res = self.client.post("/api/recommend", json={"environments": ["Lakes"], "month": "Jul", "top_k": 5}).json()
        scores = [r["score"] for r in res["results"]]
        self.assertEqual(len(scores), 5)
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_budget(self):
        res = self.client.post("/api/budget", json={"destination_id": "murree", "travellers": 3, "days": 2}).json()
        self.assertLessEqual(res["total"]["low"], res["total"]["mid"])
        self.assertLessEqual(res["total"]["mid"], res["total"]["high"])
        self.assertEqual(len(res["tiers"]), 3)

    def test_itinerary_falls_back_without_key(self):
        with mock.patch.object(settings, "GEMINI_API_KEY", None):
            res = self.client.post("/api/itinerary", json={"destination_id": "murree", "days": 3, "use_weather": False}).json()
        self.assertEqual(res["source"], "template")
        self.assertEqual(len(res["days"]), 3)
        self.assertIn("# ", res["markdown"])

    def test_compare_needs_two(self):
        self.assertEqual(self.client.get("/api/compare", params={"ids": "murree"}).status_code, 400)
        res = self.client.get("/api/compare", params={"ids": "murree,taxila"}).json()
        self.assertEqual(len(res["destinations"]), 2)
        r = res["radar"]["data"][0]["r"]
        self.assertTrue(all(isinstance(v, (int, float)) for v in r), "radar values must not be NaN/None")

    def test_insights_and_map(self):
        self.assertIn("season", self.client.get("/api/insights").json()["charts"])
        self.assertEqual(len(self.client.get("/api/map").json()["points"]), 49)

    def test_chat_offline(self):
        with mock.patch.object(settings, "GEMINI_API_KEY", None):
            res = self.client.post("/api/chat", json={"messages": [{"role": "user", "text": "lake trip in Jul, 30k"}]}).json()
        self.assertEqual(res["source"], "offline")
        self.assertTrue(res["destinations"])


class TestAgent(unittest.TestCase):
    def test_tool_loop(self):
        fake = FakeGemini(call("estimate_trip_budget", {"name": "murree", "travellers": 2, "days": 2}),
                          text("A 2-day Murree trip costs about PKR 40,000 in total."))
        out = agent.chat([{"role": "user", "text": "budget for murree?"}], "key", session=fake, sleep=lambda s: None)
        self.assertEqual(out["tools_used"], ["estimate_trip_budget"])
        self.assertEqual([d["id"] for d in out["destinations"]], ["murree"])
        # second request must carry the model's call and our function response
        second = fake.bodies[1]["contents"]
        self.assertIn("functionCall", second[-2]["parts"][0])
        result = second[-1]["parts"][0]["functionResponse"]["response"]["result"]
        self.assertEqual(result["destination"], "Murree")

    def test_unknown_destination_returns_error_to_model(self):
        out = agent.run_tool("get_destination_details", {"name": "Atlantis"}, [])
        self.assertIn("error", out)

    def test_bad_args_do_not_crash(self):
        out = agent.run_tool("search_destinations", {"colour": "blue"}, [])
        self.assertIn("error", out)

    def test_resolve_fuzzy(self):
        from api import core
        self.assertEqual(core.resolve("skardu")["id"], "skardu-shangrila")
        self.assertEqual(core.resolve("Fairy Meadow")["id"], "fairy-meadows-nanga-parbat-viewpoint")

    def test_rejects_bad_key(self):
        class Denied(FakeGemini):
            def post(self, *a, **k):
                return FakeResponse({}, 403)
        with self.assertRaises(agent.AgentError):
            agent.chat([{"role": "user", "text": "hi"}], "bad", session=Denied(), sleep=lambda s: None)


if __name__ == "__main__":
    unittest.main()
