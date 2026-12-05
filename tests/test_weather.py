import unittest

import requests

from src.weather import WeatherError, describe_code, fetch_forecast, heads_up, parse_forecast, summarise
from tests.fakes import FakeResponse, FakeSession

PAYLOAD = {"daily": {
    "time": ["2026-12-01", "2026-12-02", "2026-12-03"],
    "weather_code": [0, 63, 95],
    "temperature_2m_max": [12.0, 41.5, 9.0],
    "temperature_2m_min": [-2.0, 20.0, 1.0],
    "precipitation_sum": [0.0, 14.0, 3.0],
    "precipitation_probability_max": [5, 90, 40],
    "wind_speed_10m_max": [10.0, 25.0, 55.0],
}}


class WeatherTests(unittest.TestCase):
    def test_parse(self):
        df = parse_forecast(PAYLOAD)
        self.assertEqual(len(df), 3)
        self.assertEqual(df.loc[0, "summary"], "Clear sky")
        self.assertEqual(df.loc[2, "summary"], "Thunderstorm")
        self.assertEqual(str(df["date"].iloc[0].date()), "2026-12-01")

    def test_parse_rejects_garbage(self):
        with self.assertRaises(WeatherError):
            parse_forecast({"error": True})

    def test_unknown_code(self):
        self.assertEqual(describe_code(12345)[0], "Unknown")
        self.assertEqual(describe_code(None)[0], "Unknown")

    def test_fetch_builds_expected_request(self):
        s = FakeSession(FakeResponse(200, PAYLOAD))
        df = fetch_forecast(35.04, 75.35, days=40, elevation_m=4114, session=s)
        _, url, kw = s.requests[0]
        self.assertIn("open-meteo", url)
        self.assertEqual(kw["params"]["forecast_days"], 16)      # clamped to the API maximum
        self.assertEqual(kw["params"]["elevation"], 4114)
        self.assertEqual(kw["params"]["timezone"], "Asia/Karachi")
        self.assertIn("temperature_2m_max", kw["params"]["daily"])
        self.assertEqual(len(df), 3)

    def test_network_failure_becomes_weather_error(self):
        with self.assertRaises(WeatherError):
            fetch_forecast(1, 1, session=FakeSession(requests.ConnectionError("boom")))

    def test_http_error_becomes_weather_error(self):
        with self.assertRaises(WeatherError):
            fetch_forecast(1, 1, session=FakeSession(FakeResponse(500, {})))

    def test_bad_json_becomes_weather_error(self):
        with self.assertRaises(WeatherError):
            fetch_forecast(1, 1, session=FakeSession(FakeResponse(200, None, text="<html>")))

    def test_heads_up_flags_hazards(self):
        alerts = " ".join(heads_up(parse_forecast(PAYLOAD)))
        self.assertIn("Heavy rain", alerts)
        self.assertIn("Very hot", alerts)
        self.assertIn("Freezing", alerts)
        self.assertIn("Strong winds", alerts)

    def test_summarise(self):
        self.assertIn("Next 3 days", summarise(parse_forecast(PAYLOAD)))


if __name__ == "__main__":
    unittest.main()
