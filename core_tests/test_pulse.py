import json
from pathlib import Path
import tempfile
import unittest
from urllib.error import HTTPError

from rehoboam import archive, catalog, pulse
from rehoboam.live import InvalidFeed
from rehoboam.parsers import parse

ROOT = Path(__file__).resolve().parents[1]
NOW = 1798156800  # 2026-12-25T00:00Z
FEEDS = {f.key: f for f in catalog.PULSE}


def fred_csv(code, rows):
    return ("observation_date," + code + "\n" + "".join(f"{d},{v}\n" for d, v in rows)).encode()


def fixtures():
    """One plausible response per URL, in each provider's documented layout."""
    days = [f"2026-{m:02d}-{d:02d}" for m in (9, 10, 11, 12) for d in range(1, 29) if (m, d) < (12, 24)]
    body = {}
    for f in catalog.PULSE:
        if f.kind == "fred":
            rows = [(d, round(20 + (i % 7) * 0.5, 2)) for i, d in enumerate(days)]
            rows.insert(5, ("2026-09-29", "."))
            rows.append(("2026-12-24", 45.0))  # a spike on the last complete day
            rows.append(("2026-12-25", 21.0))  # today: provisional, dropped
            body[f.url] = fred_csv(f.params["code"], rows)
    body[FEEDS["solar_wind"].url] = json.dumps(
        [{"time_tag": f"2026-12-24T{h:02d}:{m:02d}:10", "active": active, "source": src,
          "proton_speed": (400 + h) if active else 9999, "proton_density": 3.1}
         for h in range(24) for m in (0, 30) for active, src in ((True, "IMAP"), (False, "ACE"))]
        + [{"time_tag": "2026-12-25T00:00:10", "active": True, "proton_speed": 999},
           {"time_tag": "2026-12-24T05:10:10", "active": True, "proton_speed": None}]).encode()
    body[FEEDS["xray"].url] = json.dumps(
        [{"time_tag": f"2026-12-24T{h:02d}:{m:02d}:00Z", "satellite": 18, "flux": 1e-7 * (1 + m),
          "observed_flux": 1e-7, "electron_correction": 0, "electron_contaminaton": False,
          "energy": band} for h in range(24) for m in (0, 1) for band in ("0.05-0.4nm", "0.1-0.8nm")]).encode()
    body[FEEDS["quakes_significant"].url] = json.dumps(
        {"type": "FeatureCollection", "metadata": {"generated": (NOW - 600) * 1000},
         "features": [{"id": "a", "properties": {"time": (NOW - 86400 * 2) * 1000}},
                      {"id": "a", "properties": {"time": (NOW - 86400 * 2) * 1000}},
                      {"id": "b", "properties": {"time": (NOW - 3600) * 1000}},
                      {"id": "c", "properties": {"time": (NOW + 60) * 1000}}]}).encode()
    body[FEEDS["wildfires"].url] = json.dumps({"title": "EONET", "events": [
        {"id": "E1", "closed": None, "categories": [{"id": "wildfires", "title": "Wildfires"}]},
        {"id": "E2", "closed": None, "categories": [{"id": "wildfires", "title": "Wildfires"}]},
        {"id": "E3", "closed": "2026-12-20T00:00:00Z", "categories": [{"id": "wildfires"}]},
        {"id": "E4", "closed": None, "categories": [{"id": "severeStorms", "title": "Severe Storms"}]}]}).encode()
    body[FEEDS["gdacs"].url] = json.dumps({"type": "FeatureCollection", "features": [
        {"properties": {"eventtype": "EQ", "alertlevel": "Orange"}},
        {"properties": {"eventtype": "FL", "alertlevel": "Green"}},
        {"properties": {"eventtype": "TC", "alertlevel": "Red"}}]}).encode()
    body[FEEDS["conflict_news"].url] = json.dumps({"query_details": {}, "timeline": [{
        "series": "Volume Intensity", "data": [{"date": f"202612{d:02d}T{h:02d}0000Z", "value": 0.1 * d}
                                               for d in range(1, 26) for h in (0, 12)]}]}).encode()
    for f in catalog.PULSE:
        if f.kind == "portwatch":
            body[f.url] = json.dumps({"features": [
                {"attributes": {"date": (NOW - 86400 * i) * 1000, "portname": "x", "n_total": 40 + i}}
                for i in range(3, 60)]}).encode()
        if f.kind == "kalshi_ladder":
            body[f.url] = kalshi_ladder()
    body[FEEDS["recession_2027"].url] = json.dumps({"market": {
        "ticker": "KXRECSSNBER-27", "yes_bid_dollars": "0.2500", "yes_ask_dollars": "0.2600"}}).encode()
    body[FEEDS["outbreaks"].url] = json.dumps({"@odata.context": "x", "value": [
        {"DonId": f"2026-DON{i}", "PublicationDate": f"2026-12-{d:02d}T10:00:00Z"} for i, d in enumerate((20, 18, 2))]
        + [{"DonId": "old", "DateCreated": "2026-11-01T09:00:00.000Z"}]}).encode()
    body[FEEDS["tropical_storms"].url] = b'{ "activeStorms": [] }'
    body[FEEDS["volcano_alerts"].url] = json.dumps([{"volcano_name": "Great Sitkin", "color_code": "ORANGE"},
                                                    {"volcano_name": "Kilauea", "color_code": "YELLOW"}]).encode()
    return body


def kalshi_ladder():
    """Two events; the nearer one implies a median of 4.625 (P(above 4.5)=0.60, P(above 4.75)=0.40)."""
    def market(event, close, strike, bid, ask):
        return {"ticker": f"{event}-T{strike}", "event_ticker": event, "close_time": close,
                "strike_type": "greater", "floor_strike": strike,
                "yes_bid_dollars": f"{bid:.4f}", "yes_ask_dollars": f"{ask:.4f}"}
    near = [market("X-27JAN", "2027-01-27T19:00:00Z", k, b, a) for k, b, a in
            ((4.0, .97, .99), (4.25, .9, .94), (4.5, .58, .62), (4.75, .38, .42), (5.0, .03, .06), (5.25, .05, .08))]
    far = [market("X-27MAR", "2027-03-17T19:00:00Z", k, .5, .5) for k in (3.0, 4.0, 5.0)]
    done = [market("X-26DEC", "2026-12-24T19:00:00Z", 1.0, .99, 1.0)]
    return json.dumps({"markets": far + near + done, "cursor": ""}).encode()


def network(body, fail=()):
    """A fake fetch keyed by each feed's URL template."""
    def fetch(url):
        for f in catalog.PULSE:
            if url == f.url or ("{" in f.url and url.startswith(f.url.split("{")[0])):
                if f.key in fail:
                    raise OSError("timeout")
                return body[f.url]
        raise AssertionError("unexpected URL " + url)
    return fetch


class ArchiveTests(unittest.TestCase):
    def test_reingest_is_idempotent_and_corrections_keep_old_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.jsonl"
            first = archive.ingest(path, [("2026-12-01", 1.0), ("2026-12-02", 2.0)], 100, "a")
            again = archive.ingest(path, [("2026-12-01", 1.0), ("2026-12-02", 2.0)], 200, "a")
            self.assertEqual((first["added"], again["added"], again["unchanged"]), (2, 0, 2))
            lines = path.read_text()
            fixed = archive.ingest(path, [("2026-12-02", 2.5), ("2026-12-03", 3.0)], 300, "b")
            self.assertTrue(path.read_text().startswith(lines))
            self.assertEqual((fixed["added"], fixed["revised"], fixed["revisions"]), (1, 1, 1))
            records = archive.load(path)
            self.assertEqual(archive.as_of(records, 250), {"2026-12-01": 1.0, "2026-12-02": 2.0})
            self.assertEqual(archive.latest(records)["2026-12-02"], 2.5)
            self.assertEqual([r["rev"] for r in records if r["t"] == "2026-12-02"], [1, 2])


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.body = fixtures()

    def run_feed(self, key):
        return parse(self.body[FEEDS[key].url], FEEDS[key], NOW)

    def test_fred_drops_missing_and_today(self):
        points = self.run_feed("vix")
        self.assertEqual(points[-1], ("2026-12-24", 45.0))
        self.assertNotIn("2026-09-29", dict(points))
        bad = FEEDS["vix"].url.replace("VIXCLS", "OTHER")
        with self.assertRaises(InvalidFeed):
            parse(b"observation_date,OTHER\n2026-01-01,1\n", FEEDS["vix"], NOW)
        with self.assertRaises(InvalidFeed):
            parse(b"<html>blocked</html>", FEEDS["vix"], NOW)
        self.assertTrue(bad)

    def test_space_weather_hours(self):
        wind = self.run_feed("solar_wind")
        self.assertEqual(len(wind), 24)
        self.assertEqual(wind[3], ("2026-12-24T03:00Z", 403.0))
        xray = dict(self.run_feed("xray"))
        self.assertAlmostEqual(xray["2026-12-24T10:00Z"], 2e-7)

    def test_event_counts(self):
        quakes = dict(self.run_feed("quakes_significant"))
        self.assertEqual(quakes["2026-12-23"], 1.0)
        self.assertNotIn("2026-12-25", quakes)
        self.assertEqual(self.run_feed("wildfires"), [("2026-12-25T00:00Z", 2.0)])
        self.assertEqual(parse(self.body[FEEDS["storms"].url], FEEDS["storms"], NOW)[0][1], 1.0)
        self.assertEqual(self.run_feed("gdacs")[0][1], 2.0)

    def test_prediction_markets_and_counts(self):
        self.assertEqual(self.run_feed("fed_implied"), [("2026-12-25T00:00Z", 4.625)])
        self.assertEqual(self.run_feed("recession_2027")[0][1], 0.255)
        self.assertEqual(self.run_feed("outbreaks")[0][1], 3.0)
        self.assertEqual(self.run_feed("tropical_storms")[0][1], 0.0)
        self.assertEqual(self.run_feed("volcano_alerts")[0][1], 2.0)
        low = json.loads(kalshi_ladder())
        for m in low["markets"]:
            m["yes_bid_dollars"] = m["yes_ask_dollars"] = "0.1000"
        with self.assertRaises(InvalidFeed):
            parse(json.dumps(low).encode(), FEEDS["fed_implied"], NOW)

    def test_news_and_shipping(self):
        news = self.run_feed("conflict_news")
        self.assertEqual(news[-1][0], "2026-12-24")
        self.assertAlmostEqual(news[-1][1], 2.4)
        ships = self.run_feed("hormuz")
        self.assertEqual(ships[-1], ("2026-12-22", 43.0))
        with self.assertRaises(InvalidFeed):
            parse(b'{"features":[{"attributes":{"date":1,"other":2}}]}', FEEDS["hormuz"], NOW)
        with self.assertRaises(InvalidFeed):
            parse(b"Please limit requests to one every 5 seconds", FEEDS["conflict_news"], NOW)


class PulseTests(unittest.TestCase):
    def test_collect_archives_flags_and_keeps_failures_honest(self):
        fetch = network(fixtures(), fail={"gdacs"})
        with tempfile.TemporaryDirectory() as tmp:
            first = pulse.collect(tmp, now=NOW, fetch=fetch, wait=lambda s: None)
            vix = first["feeds"]["vix"]
            self.assertEqual((vix["status"], vix["asof"], vix["value"]), ("ok", "2026-12-24", 45.0))
            self.assertTrue(vix["unusual"])
            self.assertEqual(first["feeds"]["gdacs"]["status"], "unavailable")
            self.assertNotIn("value", first["feeds"]["gdacs"])
            self.assertEqual(first["feeds"]["hormuz"]["status"], "ok")
            again = pulse.collect(tmp, now=NOW + 3600, fetch=fetch, wait=lambda s: None)
            self.assertEqual(again["feeds"]["vix"]["added"], 0)
            self.assertEqual(again["feeds"]["vix"]["n"], vix["n"])
            stale = pulse.collect(tmp, now=NOW + 86400 * 20, fetch=fetch, wait=lambda s: None)
            self.assertEqual(stale["feeds"]["vix"]["status"], "late")
            saved = json.loads((Path(tmp) / "pulse.json").read_text())
            self.assertEqual(saved["registered"], len(catalog.registry()))

    def test_rate_limited_feed_retries_slowly_and_reports_the_code(self):
        body, calls, waits = fixtures(), [], []
        news = FEEDS["conflict_news"].url
        def fetch(url):
            if url == news:
                calls.append(url)
                if len(calls) < 3:
                    raise HTTPError(url, 429, "Too Many Requests", None, None)
            return network(body)(url)
        with tempfile.TemporaryDirectory() as tmp:
            report = pulse.collect(tmp, now=NOW, fetch=fetch, wait=waits.append)
            self.assertEqual((len(calls), [w for w in waits if w >= 8]), (3, [8, 16]))
            self.assertIn(1.5, waits)  # Kalshi requests are spaced out
            self.assertEqual(report["feeds"]["conflict_news"]["status"], "ok")
            def refuse(url):
                raise HTTPError(url, 404, "Not Found", None, None)
            gone = pulse.collect(tmp, now=NOW, fetch=refuse, wait=waits.append)
            self.assertEqual(gone["feeds"]["vix"]["status"], "HTTP 404")
            self.assertEqual(gone["feeds"]["vix"]["value"], 45.0)  # last archived value, flagged

    def test_date_window_is_filled(self):
        url = pulse.resolve(FEEDS["gdacs"], NOW)
        self.assertIn("fromdate=2026-11-25&todate=2026-12-25", url)
        self.assertNotIn("{", url)

    def test_robust_z_needs_history_and_spread(self):
        self.assertIsNone(pulse.robust_z([1.0] * 40, 5.0))
        self.assertIsNone(pulse.robust_z([1.0, 2.0], 5.0))
        self.assertGreater(pulse.robust_z([1.0, 2.0, 3.0] * 20, 30.0), 3.5)
        self.assertLess(abs(pulse.robust_z([1e-7, 2e-7, 4e-7] * 20, 2e-7, True)), 1)


class CatalogTests(unittest.TestCase):
    def test_keys_unique_and_docs_in_sync(self):
        keys = [f.key for f in catalog.registry()]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertGreaterEqual(len([f for f in catalog.registry() if f.engine == "pulse"]), 36)  # new sources welcome
        self.assertTrue(all(f.url.startswith("https://") for f in catalog.registry()))
        self.assertEqual((ROOT / "docs" / "SOURCES.md").read_text(), catalog.markdown(),
                         "docs/SOURCES.md is out of date: run python -m rehoboam.catalog > docs/SOURCES.md")


class BadgeTest(unittest.TestCase):
    def test_badge_counts_fresh_feeds(self):
        from rehoboam import pulse as p
        feeds = {f"f{i}": {"status": "ok"} for i in range(9)}
        self.assertEqual(p.badge(dict(feeds=feeds)), dict(schemaVersion=1, label="live sources", message="9/9 fresh",
                                                         color="brightgreen", cacheSeconds=3600))
        feeds["late"] = {"status": "late"}
        self.assertEqual(p.badge(dict(feeds=feeds))["color"], "yellow")
        self.assertEqual(p.badge(dict(feeds={}))["color"], "red")


if __name__ == "__main__":
    unittest.main()
