from datetime import datetime, timezone
import unittest
from rehoboam.live import WINDOW as W, HOUR, URLS, cycle, empty, summary

T = 1797897600 // W * W


def feeds(end, positive=False):
    times = range(end - 48 * 3 * HOUR, end, 3 * HOUR)
    kp = [{"time_tag": datetime.fromtimestamp(t, timezone.utc).isoformat(),
           "Kp": 4 if positive else 1, "station_count": 7} for t in times]
    events = [{"id":str(i), "properties":{"time":1000*(end-10-i), "type":"earthquake",
                                           "mag":4.5}} for i in range(5 if positive else 1)]
    return dict(noaa=kp, usgs={"type":"FeatureCollection", "features":events,
        "metadata":{"generated":1000*(end+2*HOUR),"url":URLS["usgs"],
                    "count":len(events), "status":200}})


def run(old, end=T, positive=False):
    return cycle(old, feeds(end, positive), end+2*HOUR)


class LiveTests(unittest.TestCase):
    def test_freeze_resolve_once_and_learn(self):
        first = run(empty())
        self.assertEqual(first, run(first))
        second = run(first, T+W)
        third = run(second, T+2*W, True)
        revised = run(third, T+2*W)
        for key in URLS:
            f = first["feeds"][key]["rows"][0]
            self.assertEqual(f["start"], T+W)
            self.assertLess(f["issued"], f["start"])
            self.assertNotIn("y", second["feeds"][key]["rows"][0])
            rows = third["feeds"][key]["rows"]
            self.assertEqual(rows[0]["p"], f["p"])
            self.assertEqual(rows[0]["y"], 1)
            self.assertTrue(rows[0]["surprise"])
            self.assertNotEqual(rows[2]["weights"], rows[0]["weights"])
            self.assertEqual(revised["feeds"][key]["rows"], rows)
            self.assertEqual(summary(revised)["feeds"][key]["n"], 1)

    def test_outage_and_partial_data(self):
        inputs = feeds(T)
        inputs["noaa"].pop(-1)
        a = cycle(empty(), inputs, T+2*HOUR)
        self.assertFalse(a["feeds"]["noaa"]["rows"])
        self.assertEqual(len(a["feeds"]["usgs"]["rows"]), 1)
        b = cycle(a, inputs, T+2*W+2*HOUR)
        self.assertIn("stale", b["feeds"]["usgs"]["status"])
        self.assertNotIn("y", b["feeds"]["usgs"]["rows"][0])
        c = cycle(b, {}, T+3*W)
        self.assertEqual(c["feeds"]["usgs"]["rows"], b["feeds"]["usgs"]["rows"])

    def test_no_duplicate_counts_or_late_issue(self):
        d = feeds(T)
        d["usgs"]["features"] *= 5
        d["usgs"]["metadata"]["count"] = 5
        a = cycle(empty(), d, T+2*HOUR)
        self.assertEqual(a["feeds"]["usgs"]["rows"][0]["values"][-1], 1)
        self.assertFalse(cycle(empty(), d, T+W-60)["feeds"]["noaa"]["rows"])

    def test_backups_cover_skipped_runs(self):
        first = run(empty())
        # The scheduler skips every run for 15 hours.
        later = run(first, T+3*W)
        self.assertEqual(run(later, T+3*W), later)
        for key in URLS:
            early = first["feeds"][key]["early"]
            self.assertEqual([(r["start"], r["gap"]) for r in early], [(T+2*W, 3), (T+3*W, 4)])
            rows = later["feeds"][key]["rows"]
            self.assertEqual([r["start"] for r in rows], [T+W, T+2*W, T+3*W, T+4*W])
            self.assertEqual([r["gap"] for r in rows], [2, 3, 4, 2])
            self.assertTrue(all(r["issued"] < r["start"] for r in rows))
            self.assertEqual(rows[1]["p"], early[0]["p"])
            self.assertEqual(rows[1]["y"], 0)
            self.assertEqual(summary(later)["feeds"][key]["backups"], 1)  # T+3W not closed yet
            self.assertNotIn("early", summary(later)["feeds"][key])

    def test_primary_forecast_replaces_backup(self):
        first = run(empty())
        second = run(first, T+W)
        for key in URLS:
            rows = second["feeds"][key]["rows"]
            self.assertEqual([(r["start"], r["gap"]) for r in rows], [(T+W, 2), (T+2*W, 2)])
            kept = [(r["start"], r["gap"]) for r in second["feeds"][key]["early"]]
            self.assertEqual(kept, [(T+2*W, 3), (T+3*W, 4), (T+3*W, 3), (T+4*W, 4)])

    def test_gap_two_matches_original_rule(self):
        from rehoboam.live import experts
        bits = [0, 1, 1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 0, 0, 1, 1, 0, 1, 1]
        original = [v for i, v in enumerate(bits[2:]) if bits[i] == bits[-1]]
        self.assertEqual(experts(bits)[2], (1 + sum(original)) / (len(original) + 2))

    def test_drift_only_with_twelve_outcomes(self):
        a = run(empty())
        row = dict(y=1, experts=[1,.4,.1], surprise=True, loss=.5, baseline_loss=0)
        a["feeds"]["usgs"]["rows"] = [row] * 11
        self.assertFalse(summary(a)["feeds"]["usgs"]["drift"])
        a["feeds"]["usgs"]["rows"].append(row)
        self.assertTrue(summary(a)["feeds"]["usgs"]["drift"])
