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

    def test_drift_only_with_twelve_outcomes(self):
        a = run(empty())
        row = dict(y=1, experts=[1,.4,.1], surprise=True, loss=.5, baseline_loss=0)
        a["feeds"]["usgs"]["rows"] = [row] * 11
        self.assertFalse(summary(a)["feeds"]["usgs"]["drift"])
        a["feeds"]["usgs"]["rows"].append(row)
        self.assertTrue(summary(a)["feeds"]["usgs"]["drift"])
