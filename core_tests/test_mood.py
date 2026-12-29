import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError

from rehoboam import mood

NOW = 1798416000  # 2026-12-28T00:00Z
SECRET_POST = "Terrified about the flood reaching our street tonight, please help"


def fake_classifier(texts):
    """Keyword stand-in for the model: one strong label per text."""
    out = []
    for t in texts:
        p = [0.02] * len(mood.LABELS)
        low = t.lower()
        label = ("fear" if any(w in low for w in ("terrified", "flood", "quake")) else
                 "anger" if "outrage" in low else
                 "joy" if any(w in low for w in ("win", "celebrat", "happy")) else "neutral")
        p[mood.LABELS.index(label)] = 0.95
        out.append(p)
    return out


def attention():
    def google(geo, rows):
        return dict(source="google", geo=geo, status="ok", rows=rows)
    return dict(published_at="2026-12-27T23:00:00Z",
                regions=[dict(geo="IN", name="India"), dict(geo="US", name="United States")],
                feeds=[
                    google("IN", [dict(title="cricket final", value=500, news=[
                        dict(title="India win the cricket final in a thrilling chase"),
                        dict(title="Fans celebrate across the country after the win")]),
                        dict(title="assam flood", value=200, news=[dict(title="Flood waters rise in Assam as rivers swell")])]),
                    google("US", [dict(title="tariff", value=1000, news=[dict(title="Outrage as new tariff announced on imports")])]),
                    google("JP", [dict(title="地震", value=900, news=[dict(title="地震の速報 最新情報")])]),
                    dict(source="hn", geo="ALL", status="ok", rows=[dict(title="Show HN: I built a happy little compiler")]),
                ])


def network(fail=()):
    statuses = [dict(language="en", sensitive=False, content="<p>" + SECRET_POST + "</p>"),
                dict(language="en", sensitive=True, content="<p>Spoiler content that should be skipped entirely</p>"),
                dict(language="de", sensitive=False, content="<p>Ein Beitrag auf Deutsch über das Wetter heute</p>")]
    fred = {"UMCSENT": "observation_date,UMCSENT\n2026-10-01,48.0\n2026-11-01,51.5\n",
            "USEPUINDXD": "observation_date,USEPUINDXD\n2026-12-25,439.51\n2026-12-26,327.70\n2026-12-27,558.52\n"}
    def get(url):
        for key in fail:
            if key in url:
                raise HTTPError(url, 429 if "gdelt" in url else 503, "refused", None, None)
        if url == mood.MASTODON:
            return json.dumps(statuses).encode()
        if "fredgraph" in url:
            return fred[url.rsplit("=", 1)[1]].encode()
        if "alternative.me" in url:
            return json.dumps({"data": [{"value": "13", "value_classification": "Extreme Fear", "timestamp": str(NOW)},
                                        {"value": "16", "value_classification": "Extreme Fear", "timestamp": str(NOW - 86400)}]}).encode()
        if "gdelt" in url:
            return json.dumps({"timeline": [{"data": [{"date": "20261226T000000Z", "value": -1.2},
                                                      {"date": "20261227T000000Z", "value": -1.6},
                                                      {"date": "20261228T000000Z", "value": 9}]}]}).encode()
        if "wikimedia" in url:
            return json.dumps({"items": [{"articles": [{"article": "Main_Page", "views": 9}, {"article": "Special:Search", "views": 8},
                                                       {"article": "Dune:_Part_Three", "views": 7}, {"article": "Clint_Eastwood", "views": 6}]}]}).encode()
        raise AssertionError(url)
    return get


class MoodTests(unittest.TestCase):
    def test_ekman_shares_sum_to_one_and_follow_the_label(self):
        shares = mood.ekman(fake_classifier(["terrified of the quake"])[0])
        self.assertAlmostEqual(sum(shares.values()), 1.0)
        self.assertEqual(max(shares, key=shares.get), "fear")
        self.assertEqual(mood.blend([shares])["dominant"], "fear")
        self.assertLess(mood.blend([shares])["polarity"], 0)

    def test_collect_scores_sources_regions_and_topics_without_publishing_posts(self):
        report = mood.collect(attention(), fake_classifier, now=NOW, get=network(), wait=lambda s: None)
        self.assertEqual(report["sources"]["news"]["n"], 4)
        self.assertEqual(report["sources"]["mastodon"]["n"], 1)  # sensitive and German posts skipped
        self.assertEqual(report["sources"]["mastodon"]["dominant"], "fear")
        self.assertEqual(report["sources"]["hn"]["dominant"], "joy")
        self.assertEqual(sorted(report["regions"]), ["IN", "US"])  # Japanese headlines are not scored
        self.assertEqual(report["regions"]["US"]["dominant"], "anger")
        cricket = next(t for t in report["topics"] if t["topic"] == "cricket final")
        self.assertEqual((cricket["n"], cricket["dominant"]), (2, "joy"))
        self.assertEqual(report["regions"]["IN"]["topics"], 2)
        self.assertNotIn(SECRET_POST, json.dumps(report))
        ind = report["indicators"]
        self.assertEqual((ind["consumer_sentiment"]["value"], ind["consumer_sentiment"]["status"]), (51.5, "ok"))
        self.assertEqual((ind["crypto_fear_greed"]["value"], ind["crypto_fear_greed"]["label"]), (13.0, "Extreme Fear"))
        self.assertEqual(ind["news_tone"]["asof"], "2026-12-27")  # today's partial day dropped
        self.assertEqual([a["title"] for a in report["curiosity"]["articles"]], ["Dune: Part Three", "Clint Eastwood"])

    def test_failures_stay_isolated_and_gdelt_retries(self):
        waits = []
        report = mood.collect(attention(), fake_classifier, now=NOW, get=network(fail=("gdelt", "mastodon")),
                              wait=waits.append)
        self.assertEqual(waits, [8, 16])
        self.assertEqual(report["indicators"]["news_tone"]["status"], "HTTPError")
        self.assertEqual(report["sources"]["mastodon"]["status"], "HTTPError")
        self.assertEqual(report["indicators"]["policy_uncertainty"]["status"], "ok")
        self.assertEqual(report["overall"]["n"], 2)  # news and Hacker News still blend

    def test_publish_appends_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = mood.publish(tmp, mood.collect(attention(), fake_classifier, now=NOW, get=network(), wait=lambda s: None))
            path = Path(tmp) / "mood" / "history.jsonl"
            before = path.read_text()
            second = mood.publish(tmp, mood.collect(attention(), fake_classifier, now=NOW + 10800, get=network(), wait=lambda s: None))
            self.assertTrue(path.read_text().startswith(before))
            self.assertEqual((len(first["history"]), len(second["history"])), (1, 2))
            saved = json.loads((Path(tmp) / "mood" / "latest.json").read_text())
            self.assertEqual(saved["history"][-1]["t"], "2026-12-28T03:00:00Z")

    def test_independent_signals_and_omission_bounds(self):
        # Two simultaneous labels must not dilute each other.
        vectors = {f"sample {k}": [x if label == "curiosity" else 0.8 if label == "confusion" else 0
                                 for label in mood.LABELS] for k, x in enumerate([0, 0.1, 0.2, 0.3, 0.9])}
        rows = list(vectors)
        p = mood.profile(rows + rows[:2], vectors)
        self.assertEqual(p["n"], 5)
        self.assertEqual(len(p["means"]), 27)
        self.assertAlmostEqual(p["means"]["curiosity"], 0.3)
        self.assertAlmostEqual(p["means"]["confusion"], 0.8)
        self.assertEqual(p["omit_one"]["curiosity"], [0.15, 0.375])
        self.assertEqual(mood.profile(rows[:4], vectors), {"n": 4})
        self.assertEqual(mood.profile(rows[:1], vectors, topic=True), {"n": 1})

    def test_psychology_scope_and_history(self):
        a = attention()
        first = a["feeds"][0]["rows"][0]
        first["id"] = "cricket-id"
        first["news"].extend({"title": "Excitement around the new match " + str(i)} for i in range(4))
        report = mood.collect(a, fake_classifier, now=NOW, get=network(), wait=lambda s: None)
        p = report["psychology"]
        self.assertEqual(p["regions"]["IN"]["n"], 7)
        self.assertEqual(p["regions"]["US"], {"n": 1})
        self.assertEqual(p["sources"]["news"]["n"], 8)
        self.assertEqual(p["sources"]["mastodon"], {"n": 1})
        cricket = next(t for t in report["topics"] if t["id"] == "cricket-id")
        self.assertIn("optimism", cricket["signals"])
        self.assertIsNone(next(t for t in report["topics"] if t["geo"] == "US")["signals"])
        with tempfile.TemporaryDirectory() as tmp:
            saved = mood.publish(tmp, report)
            h = saved["history"][-1]["psychology"]
            self.assertEqual(h["regions"]["IN"]["means"], p["regions"]["IN"]["means"])
            self.assertNotIn("US", h["regions"])
            self.assertNotIn("omit_one", json.dumps(h))
            self.assertNotIn(SECRET_POST, json.dumps(saved))
            self.assertNotIn("Excitement around", json.dumps(saved))

    def test_bad_model_outputs_are_not_published(self):
        for bad in ([], [0.1], [float("nan")] * 28, [-1] * 28, [1.1] * 28):
            with self.assertRaises(mood.SourceError):
                mood.collect(attention(), lambda texts: [bad] * len(texts), now=NOW, get=network())

    def test_text_cleanup(self):
        self.assertEqual(mood.plain("<p>Hi&amp;bye <a href='x'>https://x.y/z</a></p>"), "Hi&bye")
        self.assertFalse(mood.english("短い"))
        self.assertTrue(mood.english("A perfectly ordinary English sentence"))


if __name__ == "__main__":
    unittest.main()
