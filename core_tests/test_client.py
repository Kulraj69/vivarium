import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "clients" / "python"))
import rehoboam_data as rd  # noqa: E402

MOOD = {"overall": {"dominant": "joy", "n": 3, "texts": 581, "polarity": 0.02,
                    "shares": {"joy": 0.11, "neutral": 0.76, "anger": 0.06}},
        "topics": [{"id": "t1", "topic": "snow", "geo": "US", "n": 3, "dominant": "joy", "polarity": 0.1,
                    "shares": {"joy": 0.2, "neutral": 0.8}, "signals": {"curiosity": 1.0}}]}
PULSE = {"feeds": {"sofr": {"name": "Secured overnight funding rate", "status": "ok", "value": 4.2, "unit": "%",
                            "unusual": True, "z": 7.42, "asof": "2026-12-30", "spark": [1, 2], "n": 403},
                   "hormuz": {"name": "Hormuz transits", "status": "late", "value": 3, "unit": "ships/day", "n": 120},
                   "brand_new": {"name": "First fetch failed", "status": "HTTPError"}}}
ARCHIVE = "\n".join(json.dumps(r) for r in [
    {"t": "2026-12-01", "v": 5.0, "rev": 1}, {"t": "2026-12-02", "v": 4.0, "rev": 1},
    {"t": "2026-12-01", "v": 6.0, "rev": 2}]) + "\n"
HISTORY = json.dumps({"t": "2026-12-29T01:00:00Z", "polarity": 0.02, "overall": {"joy": 0.1},
                      "sources": {"news": {"joy": 0.2}}}) + "\n"


def fake(address):
    if address.endswith("mood/latest.json"):
        return json.dumps(MOOD)
    if address.endswith("mood/history.jsonl"):
        return HISTORY
    if address.endswith("pulse.json"):
        return json.dumps(PULSE)
    if address.endswith("archive/hormuz.jsonl"):
        return ARCHIVE
    if address.endswith("atlas.atom"):
        return "<feed/>"
    raise AssertionError(address)


class ClientTest(unittest.TestCase):
    def test_every_endpoint_points_at_a_published_file(self):
        for name, (branch, path, what) in rd.ENDPOINTS.items():
            self.assertIn(branch, ("forecast-data", "prediction-data"))
            self.assertTrue(rd.url(name).startswith("https://raw.githubusercontent.com/Kulraj69/vivarium/"))
            self.assertTrue(what)

    def test_get_parses_by_format(self):
        self.assertEqual(rd.mood(fake)["overall"]["dominant"], "joy")
        self.assertEqual(rd.get("mood_history", fake)[0]["polarity"], 0.02)
        self.assertEqual(rd.get("feed", fake), "<feed/>")
        with self.assertRaises(KeyError):
            rd.url("nope")

    def test_series_keeps_latest_revision_and_rejects_odd_keys(self):
        self.assertEqual(rd.series("hormuz", fake), [dict(t="2026-12-01", v=6.0, rev=2), dict(t="2026-12-02", v=4.0, rev=1)])
        self.assertEqual(rd.series_keys(fake), ["hormuz", "sofr"])  # no archive yet for brand_new
        for bad in ("../secrets", "a/b", ""):
            with self.assertRaises(ValueError):
                rd.url("archive", bad)

    def test_rows_and_csv(self):
        history = rd.rows("mood_history", fake)
        self.assertEqual(history[0]["overall_joy"], 0.1)
        self.assertEqual(history[0]["news_joy"], 0.2)
        topics = rd.rows("topics", fake)
        self.assertEqual((topics[0]["topic"], topics[0]["joy"]), ("snow", 0.2))
        self.assertNotIn("signals", topics[0])
        pulse = rd.rows("pulse", fake)
        self.assertNotIn("spark", pulse[0])
        self.assertEqual(rd.to_csv(rd.series("hormuz", fake)).splitlines()[0], "t,v,rev")

    def test_summary_reads_like_a_sentence(self):
        text = rd.summary(fake)
        self.assertIn("Mood: mostly neutral, strongest feeling joy (11%), 581 texts scored", text)
        self.assertIn("Live sources: 1 of 3 fresh", text)
        self.assertIn("Unusual: Secured overnight funding rate at 4.2 % (+7.4 robust SDs, as of 2026-12-30)", text)


if __name__ == "__main__":
    unittest.main()
