import unittest

import requests

from src.places import PlacesError, nearby_attractions, parse_places
from tests.fakes import FakeResponse, FakeSession


class PlacesTests(unittest.TestCase):
    PAYLOAD = [
        {"xid": "1", "name": "Baltit Fort", "dist": 120.4, "rate": 3, "kinds": "historic_architecture,fortifications",
         "point": {"lon": 74.66, "lat": 36.32}},
        {"xid": "2", "name": "", "dist": 5, "point": {"lon": 1, "lat": 1}},          # unnamed -> dropped
        {"xid": "3", "name": "No point", "dist": 5},                                  # no coordinates -> dropped
    ]

    def test_parse_filters_and_normalises(self):
        out = parse_places(self.PAYLOAD)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["kinds"], "historic architecture,fortifications")
        self.assertEqual(out[0]["dist_m"], 120)

    def test_parse_rejects_non_list(self):
        with self.assertRaises(PlacesError):
            parse_places({"error": "bad key"})

    def test_nearby_requires_key_and_handles_errors(self):
        with self.assertRaises(PlacesError):
            nearby_attractions(1, 1, "")
        with self.assertRaises(PlacesError):
            nearby_attractions(1, 1, "k", session=FakeSession(requests.Timeout("t")))
        s = FakeSession(FakeResponse(200, self.PAYLOAD))
        self.assertEqual(len(nearby_attractions(36.3, 74.6, "k", session=s)), 1)
        self.assertEqual(s.requests[0][2]["params"]["apikey"], "k")


if __name__ == "__main__":
    unittest.main()


class GeoTests(unittest.TestCase):
    def test_haversine_known_distance(self):
        from src.geo import haversine_km
        # Karachi -> Lahore is roughly 1,030 km as the crow flies
        self.assertAlmostEqual(haversine_km(24.8607, 67.0011, 31.5204, 74.3587), 1030, delta=25)
        self.assertEqual(haversine_km(10, 10, 10, 10), 0)

    def test_check_coordinates_flags_far_matches(self):
        import pandas as pd
        from src.geo import check_coordinates
        df = pd.DataFrame([
            {"name": "Near", "geo_query": "near", "lat": 35.0, "lon": 75.0},
            {"name": "Far", "geo_query": "far", "lat": 35.0, "lon": 75.0},
            {"name": "Unknown", "geo_query": "zzz", "lat": 35.0, "lon": 75.0},
        ])
        pk = lambda lat, lon: {"results": [{"name": "X", "latitude": lat, "longitude": lon, "country_code": "PK", "admin1": "A"},
                                           {"name": "Elsewhere", "latitude": 51, "longitude": 0, "country_code": "GB"}]}
        s = FakeSession(FakeResponse(200, pk(35.05, 75.02)), FakeResponse(200, pk(36.5, 75.0)), FakeResponse(200, {}))
        out = check_coordinates(df, threshold_km=40, session=s, sleep=lambda _: None)
        self.assertEqual(out["status"].tolist(), ["OK", "REVIEW", "NO MATCH"])
