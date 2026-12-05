import unittest

from src.formatting import fmt_pkr, months_text


class FormattingTests(unittest.TestCase):
    def test_pkr(self):
        self.assertEqual(fmt_pkr(1234567.4), "PKR 1,234,567")

    def test_months_ranges(self):
        self.assertEqual(months_text(["Apr", "May", "Jun", "Sep"]), "Apr–Jun, Sep")
        self.assertEqual(months_text(["Nov", "Dec", "Jan", "Feb", "Mar"]), "Nov–Mar")  # wraps the year end
        self.assertEqual(months_text(["Jan", "Feb", "Jun", "Jul", "Aug"]), "Jan–Feb, Jun–Aug")
        self.assertEqual(months_text([]), "Year-round")
        self.assertEqual(months_text([], empty="None noted"), "None noted")
        self.assertEqual(months_text(["Mar"]), "Mar")


if __name__ == "__main__":
    unittest.main()
