"""Renders every page with Streamlit's official AppTest harness.

Skipped automatically if Streamlit is not installed. Run after `pip install -r requirements.txt`.
The weather page tries to reach Open-Meteo; offline it shows a friendly error, which still passes.
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = ["home", "explorer", "suggestions", "itinerary", "budget_page", "weather_page", "map_page", "compare", "insights"]


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "streamlit is not installed")
class PageSmokeTests(unittest.TestCase):
    def test_every_page_renders_without_exception(self):
        from streamlit.testing.v1 import AppTest
        for page in PAGES:
            with self.subTest(page=page):
                at = AppTest.from_file(str(ROOT / "views" / f"{page}.py"), default_timeout=60).run()
                self.assertFalse(at.exception, [e.value for e in at.exception])

    def test_suggestions_form_submits(self):
        from streamlit.testing.v1 import AppTest
        at = AppTest.from_file(str(ROOT / "views" / "suggestions.py"), default_timeout=60).run()
        at.multiselect[0].set_value(["Mountains"])
        at.button[0].click().run()          # the form submit button
        self.assertFalse(at.exception, [e.value for e in at.exception])


if __name__ == "__main__":
    unittest.main()
