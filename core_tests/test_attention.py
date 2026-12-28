from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import tempfile
import unittest

from rehoboam import attention as a

NOW = datetime(2026, 12, 29, 1, tzinfo=timezone.utc)
RSS = b"""<rss xmlns:t="https://trends.google.com/trending/rss"><channel><item>
<title>Oil &amp; gas</title><t:approx_traffic>20,000+</t:approx_traffic>
<pubDate>Tue, 29 Dec 2026 00:00:00 +0000</pubDate>
<t:news_item><t:news_item_title>Oil update</t:news_item_title>
<t:news_item_url>https://example.org/news</t:news_item_url></t:news_item>
<t:news_item><t:news_item_title>Skip</t:news_item_title>
<t:news_item_url>javascript:alert(1)</t:news_item_url></t:news_item></item></channel></rss>"""


class TrendsTests(unittest.TestCase):
    def test_rss_time_links_and_units(self):
        r = a.google(RSS, NOW)[0]
        self.assertEqual((r["value"], len(r["news"]), r["title"]), (20000, 1, "Oil & gas"))
        self.assertEqual(a.google(RSS, NOW + timedelta(days=4)), [])
        self.assertEqual(a.google(RSS, NOW - timedelta(days=1)), [])
        self.assertIsNone(a.number("unavailable"))
        with self.assertRaises(ValueError):
            a.google(b"<!DOCTYPE rss>" + RSS, NOW)

    def test_previous_rank_requires_same_region_and_source(self):
        old = dict(feeds=[dict(source="google", geo="IN", status="ok",
                         observed_at=a.stamp(NOW-timedelta(hours=2)), rows=[dict(title="OIL & gas", rank=4)])])
        task = lambda: a.google(RSS, NOW)
        current = a.observe("google", "IN", task, NOW, old)
        self.assertEqual(current["rows"][0]["prior_rank"], 4)
        self.assertIn("geo=IN", current["rows"][0]["url"])
        for s, g, t in [("google", "US", NOW), ("x", "IN", NOW), ("google", "IN", NOW+timedelta(days=2))]:
            self.assertNotIn("compared_at", a.observe(s, g, task, t, old))

    def test_optional_x_and_failures(self):
        requests = []
        def get(url, headers=None):
            requests.append(url)
            if url.startswith(a.GOOGLE):
                return RSS
            if "api.x.com/" in url:
                self.assertEqual(headers["Authorization"], "Bearer private")
                return b'{"data":[{"trend_name":"#Coffee","tweet_count":20}]}'
            raise ValueError("private")
        data = a.collect({}, NOW, get, {})
        self.assertFalse(any("api.x.com/" in u for u in requests))
        self.assertEqual(sum(f["status"] == "ok" for f in data["feeds"]), len(a.REGIONS))
        data = a.collect({}, NOW, get, {"X_TREND_REGIONS": "IN", "X_BEARER_TOKEN": "private"})
        self.assertEqual(sum("api.x.com/" in u for u in requests), 1)
        self.assertNotIn("private", json.dumps(data))
        self.assertEqual(next(f for f in data["feeds"] if f["source"] == "x" and f["geo"] == "IN")["rows"][0]["value"], 20)
        with self.assertRaises(ValueError):
            a.x_trends(b'{"meta":{"location":{"country_code":"GB"}}}', "IN")

    def test_discussions_and_mastodon(self):
        day = int(NOW.timestamp())
        tag = dict(name="Data", url="https://mastodon.social/tags/Data",
                   history=[dict(day=str(day), uses="41", accounts="21")])
        self.assertEqual(a.mastodon(json.dumps([tag]), NOW)[0]["accounts"], 21)
        def get(url):
            if url.endswith("topstories.json"):
                return b"[3,4]"
            return json.dumps(dict(type="story", id=3, title="New model", time=day, descendants=15))
        self.assertEqual(len(a.hacker_news(get, NOW)), 1)

    def test_total_outage_preserves_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "latest.json"
            p.write_text("prior")
            with self.assertRaises(RuntimeError):
                a.publish(d, {"feeds": []})
            self.assertEqual(p.read_text(), "prior")
