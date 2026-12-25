import json
from pathlib import Path
import tempfile
import unittest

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
        [["time_tag", "density", "speed", "temperature"]]
        + [[f"2026-12-24 {h:02d}:{m:02d}:00.000", "3.1", str(400 + h), "90000"]
           for h in range(24) for m in (0, 30)]
        + [["2026-12-25 00:00:00.000", "3", "999", "1"], ["2026-12-24 05:10:00.000", None, None, None]]).encode()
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
    for key in ("hormuz", "suez", "panama"):
        body[FEEDS[key].url] = json.dumps({"features": [
            {"attributes": {"date": (NOW - 86400 * i) * 1000, "portname": "x", "n_total": 40 + i}}
            for i in range(3, 60)]}).encode()
    return body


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
        body = fixtures()
        down = FEEDS["gdacs"].url
        def fetch(url):
            if url == down:
                raise OSError("timeout")
            return body[url]
        with tempfile.TemporaryDirectory() as tmp:
            first = pulse.collect(tmp, now=NOW, fetch=fetch)
            vix = first["feeds"]["vix"]
            self.assertEqual((vix["status"], vix["asof"], vix["value"]), ("ok", "2026-12-24", 45.0))
            self.assertTrue(vix["unusual"])
            self.assertEqual(first["feeds"]["gdacs"]["status"], "unavailable")
            self.assertNotIn("value", first["feeds"]["gdacs"])
            self.assertEqual(first["feeds"]["hormuz"]["status"], "ok")
            again = pulse.collect(tmp, now=NOW + 3600, fetch=fetch)
            self.assertEqual(again["feeds"]["vix"]["added"], 0)
            self.assertEqual(again["feeds"]["vix"]["n"], vix["n"])
            stale = pulse.collect(tmp, now=NOW + 86400 * 20, fetch=fetch)
            self.assertEqual(stale["feeds"]["vix"]["status"], "late")
            saved = json.loads((Path(tmp) / "pulse.json").read_text())
            self.assertEqual(saved["registered"], len(catalog.registry()))

    def test_robust_z_needs_history_and_spread(self):
        self.assertIsNone(pulse.robust_z([1.0] * 40, 5.0))
        self.assertIsNone(pulse.robust_z([1.0, 2.0], 5.0))
        self.assertGreater(pulse.robust_z([1.0, 2.0, 3.0] * 20, 30.0), 3.5)
        self.assertLess(abs(pulse.robust_z([1e-7, 2e-7, 4e-7] * 20, 2e-7, True)), 1)


class CatalogTests(unittest.TestCase):
    def test_keys_unique_and_docs_in_sync(self):
        keys = [f.key for f in catalog.registry()]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len([f for f in catalog.registry() if f.engine == "pulse"]), 18)
        self.assertTrue(all(f.url.startswith("https://") for f in catalog.registry()))
        self.assertEqual((ROOT / "docs" / "SOURCES.md").read_text(), catalog.markdown())


if __name__ == "__main__":
    unittest.main()
