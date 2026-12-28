import unittest
from rehoboam import keyword_planner as k


class PlannerTests(unittest.TestCase):
    def test_regional_request_and_private_normalization(self):
        data = {"feeds": [dict(source="google", geo="IN", status="ok", rows=[dict(title="job")]),
                          dict(source="google", geo="US", status="ok", rows=[dict(title="unrelated")])]}
        b = k.payload(data, "IN")
        self.assertEqual(b["keywords"], ["job"])
        self.assertEqual(b["geoTargetConstants"], ["geoTargetConstants/2356"])
        req = k.request(b, dict(GOOGLE_ADS_CUSTOMER_ID="000-111-2222", GOOGLE_ADS_ACCESS_TOKEN="private"))
        self.assertTrue(req.full_url.endswith("/0001112222:generateKeywordHistoricalMetrics"))
        self.assertNotIn(b"private", req.data)
        response = {"results": [{"text": "jobs", "closeVariants": ["job"], "keywordMetrics": {
                    "avgMonthlySearches": "320", "competition": "MEDIUM", "highTopOfPageBidMicros": "3750000"}}]}
        self.assertEqual(list(k.normalize(response,b,"IN","INR")), [["job","IN","INR",320,"MEDIUM","","3.75"]])
        with self.assertRaises(ValueError):
            k.payload(data, "CA")
        with self.assertRaises(ValueError):
            k.request(b, dict(GOOGLE_ADS_CUSTOMER_ID="invalid"))
