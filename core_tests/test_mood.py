import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError

from rehoboam import mood

NOW = 1798416000  # 2026-12-28T00:00Z
SECRET_POST = "Terrified about the flood reaching our street tonight, please help"
SECRET_SKY = "Celebrating my happy news with everyone here today, what a win"
SECRET_LEMMY = "Outrage at the council vote that closed our local library branch"
SECRET_HANDLE = "someone.bsky.social"


def rss(titles):
    items = "".join(f"<item><title>{t} - Daily Paper</title><source url='https://x.example'>Daily Paper</source></item>"
                    for t in titles)
    return f"<?xml version='1.0'?><rss><channel><title>Top</title>{items}</channel></rss>".encode()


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
        if "news.google.com" in url:
            geo = url.rsplit("ceid=", 1)[1][:2]
            heads = {"IN": ["Floodwaters force thousands to leave their homes in Assam",
                            "Markets steady as investors wait for the budget",
                            "India win the series after a dramatic final over",
                            "Rail fares to rise from next month, ministry says",
                            "Monsoon outlook raised for the coming season",
                            "日本語の見出しはスキップされます"],
                     "US": ["Outrage grows over the new tariff on imports"]}
            if geo not in heads:
                raise HTTPError(url, 503, "refused", None, None)
            return rss(heads[geo])
        if "getFeed" in url:
            return json.dumps({"feed": [
                {"post": {"author": {"handle": SECRET_HANDLE}, "labels": [], "record": {"langs": ["en"], "text": SECRET_SKY}}},
                {"post": {"labels": [{"val": "porn"}], "record": {"langs": ["en"], "text": "Labelled post that must be skipped"}}},
                {"post": {"labels": [], "record": {"langs": ["ja"], "text": "日本語の投稿はスキップされます"}}}]}).encode()
        if "getTrends" in url:
            return json.dumps({"trends": [{"displayName": "Snow Day", "topic": "snow", "postCount": 4200, "category": "news",
                                           "startedAt": "2026-12-27T20:00:00Z", "link": "/profile/trending/snow",
                                           "actors": [{"handle": SECRET_HANDLE}]}]}).encode()
        if "lemmy" in url:
            return json.dumps({"posts": [
                {"post": {"name": SECRET_LEMMY, "nsfw": False}, "community": {"nsfw": False}, "creator": {"name": "someone"}},
                {"post": {"name": "A post in a community marked not safe for work", "nsfw": False}, "community": {"nsfw": True}}]}).encode()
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
        report = mood.collect(attention(), fake_classifier, now=NOW,
                              get=network(fail=("gdelt", "mastodon", "bsky", "lemmy", "news.google")),
                              wait=waits.append, pace=lambda s: None)
        self.assertEqual(waits, [8, 16])
        self.assertEqual(report["indicators"]["news_tone"]["status"], "HTTPError")
        self.assertEqual(report["sources"]["mastodon"]["status"], "HTTPError")
        self.assertEqual(report["indicators"]["policy_uncertainty"]["status"], "ok")
        self.assertEqual(report["sources"]["stories"]["status"], "unavailable in every country")
        self.assertEqual(report["bluesky_trends"], {"status": "HTTPError", "topics": []})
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

    def test_new_sources_scored_and_kept_private(self):
        waits = []
        report = mood.collect(attention(), fake_classifier, now=NOW, get=network(), wait=lambda s: None, pace=waits.append)
        src = report["sources"]
        self.assertEqual((src["bluesky"]["n"], src["bluesky"]["dominant"]), (1, "joy"))   # labelled and Japanese skipped
        self.assertEqual((src["lemmy"]["n"], src["lemmy"]["dominant"]), (1, "anger"))    # NSFW community skipped
        self.assertEqual(src["stories"]["n"], 6)
        self.assertEqual(report["stories"]["IN"]["n"], 5)
        self.assertEqual(report["stories"]["US"]["dominant"], "anger")
        self.assertEqual(report["stories"]["GB"], {"name": "GB", "status": "HTTPError", "n": 0})
        self.assertEqual(waits.count(2), 7)  # one pause between each of the eight countries
        self.assertEqual(report["bluesky_trends"]["topics"], [dict(
            topic="Snow Day", posts=4200, category="news", started="2026-12-27T20:00:00Z",
            url="https://bsky.app/profile/trending/snow")])
        self.assertEqual(report["overall"]["n"], 6)
        with tempfile.TemporaryDirectory() as tmp:
            text = json.dumps(mood.publish(tmp, report))
        for secret in (SECRET_POST, SECRET_SKY, SECRET_LEMMY, SECRET_HANDLE, "Daily Paper"):
            self.assertNotIn(secret, text)

    def test_google_news_retries_once_after_429(self):
        calls = []
        base = network()
        def get(url):
            if "news.google.com" in url and "IN" in url:
                calls.append(url)
                if len(calls) == 1:
                    raise HTTPError(url, 429, "slow down", None, None)
            return base(url)
        waits = []
        stories, errors = mood.gather_stories(get, waits.append)
        self.assertEqual(len(calls), 2)
        self.assertIn(12, waits)
        self.assertEqual(len(stories["IN"]), 5)
        self.assertEqual(errors["GB"], "HTTPError")

    def test_shifts_flag_unusual_emotion_after_enough_history(self):
        calm = {e: 0.0 for e in mood.EMOTIONS}
        def mix(fear, wobble=0.0):
            m = dict(calm, neutral=0.8 - fear - wobble, joy=0.1 + wobble, fear=fear, sadness=0.1)
            return m
        report = dict(overall=dict(n=3, shares=mix(0.3)), sources={}, regions={}, stories={})
        few = [dict(overall=mix(0.05)) for _ in range(5)]
        self.assertEqual(mood.shifts(report, few)["status"], "collecting")
        history = [dict(overall=mix(0.05 + 0.01 * (i % 3), 0.01 * (i % 2))) for i in range(20)]
        found = mood.shifts(report, history)
        self.assertEqual(found["status"], "ok")
        top = found["items"][0]
        self.assertEqual((top["scope"], top["key"], top["emotion"]), ("overall", "overall", "fear"))
        self.assertGreater(top["z"], mood.SHIFT_Z)
        steady = dict(report, overall=dict(n=3, shares=mix(0.06)),
                      sources={"bluesky": dict(n=30, shares=mix(0.06))})
        quiet = mood.shifts(steady, history)
        self.assertEqual(quiet["items"], [])
        self.assertEqual((quiet["checked"], quiet["pending"]), (1, ["source:bluesky"]))  # no Bluesky history yet

    def test_wikipedia_falls_back_a_day_when_yesterday_is_not_published(self):
        base = network()
        def get(url):
            if "wikimedia" in url and "2026/12/27" in url:
                raise HTTPError(url, 404, "not yet", None, None)
            return base(url)
        report = mood.collect(attention(), fake_classifier, now=NOW, get=get, wait=lambda s: None)
        self.assertEqual((report["curiosity"]["status"], report["curiosity"]["day"]), ("ok", "2026-12-26"))

    def test_publish_writes_a_shields_badge(self):
        report = mood.collect(attention(), fake_classifier, now=NOW, get=network(), wait=lambda s: None)
        with tempfile.TemporaryDirectory() as tmp:
            mood.publish(tmp, report)
            b = json.loads((Path(tmp) / "mood" / "badge.json").read_text())
        self.assertEqual((b["schemaVersion"], b["label"]), (1, "world mood"))
        top = report["overall"]["dominant"]
        self.assertIn(top, b["message"])
        self.assertEqual(b["color"], mood.BADGE_COLORS[top])
        self.assertEqual(mood.badge(dict(overall=dict(n=0)))["message"], "no data this run")

    def test_bad_model_outputs_are_not_published(self):
        for bad in ([], [0.1], [float("nan")] * 28, [-1] * 28, [1.1] * 28):
            with self.assertRaises(mood.SourceError):
                mood.collect(attention(), lambda texts: [bad] * len(texts), now=NOW, get=network(), wait=lambda s: None)

    def test_text_cleanup(self):
        self.assertEqual(mood.plain("<p>Hi&amp;bye <a href='x'>https://x.y/z</a></p>"), "Hi&bye")
        self.assertFalse(mood.english("短い"))
        self.assertTrue(mood.english("A perfectly ordinary English sentence"))


if __name__ == "__main__":
    unittest.main()
