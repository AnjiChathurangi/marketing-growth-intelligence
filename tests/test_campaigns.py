import unittest
from src.campaigns import analyze, metrics, ratio


class CampaignTests(unittest.TestCase):
    def test_cost_per_lead(self):
        self.assertEqual(analyze()[0]["cpl_usd"], 10)

    def test_linkedin_return(self):
        self.assertEqual(analyze()[1]["roas"], 4.5)

    def test_weighted_conversion(self):
        self.assertEqual(analyze()[-1]["lead_to_customer_pct"], 8.33)

    def test_zero_denominator(self):
        self.assertIsNone(ratio(1200, 0))
        self.assertEqual(ratio(0, 100), 0)

    def test_invalid_funnel(self):
        with self.assertRaises(ValueError):
            metrics({**analyze()[0], "customers": 121})
