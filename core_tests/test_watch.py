"""Behavior, isolation, reproducibility and public API tests for Rehoboam."""
from dataclasses import asdict, replace
from pathlib import Path
import json
import unittest
from fastapi.testclient import TestClient

from rehoboam.app import app
from vivarium_core.rehoboam import Civilization, RehoboamConfig
from vivarium_core.projection_ui import render_watch
from vivarium_core.watch import (assess, decide, interval, observe, onset, rank, signal,
                                 trial, watch, POLICIES)

ROOT = Path(__file__).resolve().parents[1]


class WatchTests(unittest.TestCase):
    def setUp(self):
        self.config = RehoboamConfig(population=8, districts=2, population_cap=30,
                                     ticks=16, checkpoint=2, shock_start=5, shock_end=13)
        self.example = json.loads((ROOT / "rehoboam_examples/watch.json").read_text())

    def test_pre_crisis_signal_and_timing(self):
        cfg = RehoboamConfig(**self.example["config"])
        world = Civilization(replace(cfg, support_daily=0))
        measurements = [observe(world) for _ in range(16)]
        for n in range(16):
            self.assertIsNone(signal(measurements[:n]))
        self.assertEqual(signal(measurements), self.example["scans"][0]["signal"])
        self.assertEqual(signal(measurements)["current_shortfall"], 0)
        self.assertEqual(signal(measurements)["loss_pct"], 75)
        self.assertLess(self.example["through"], self.example["audit"]["first_shortfall"])
        self.assertEqual(onset(world.run()), self.example["audit"]["onset"])

    def test_forecast_ignores_future_recovery(self):
        # Recovery dates differ, but observations through step 8 are identical.
        reports = []
        for end in (9, 16):
            w = Civilization(replace(self.config, shock_end=end, support_daily=0))
            w.run(8)
            before = w.snapshot()
            reports.append(assess(w, {"epoch": 8, "loss_pct": 80}, 5, 3, 2, 12))
            self.assertEqual(w.snapshot(), before)
        self.assertEqual(*reports)

    def test_no_aid_and_zero_budget(self):
        world = Civilization(self.config)
        world.run(2)
        sample = trial(world, 1, "check", 0, POLICIES)
        for key in ("cash", "supply"):
            self.assertEqual(sample["arms"][key], sample["arms"]["shock"])
        self.assertEqual(sample["arms"]["reserve"]["spent"], 0)

    def test_crisis_requires_two_steps(self):
        rows = [dict(tick=i, population=10, births=0, deaths=0, shortfall=x)
                for i, x in enumerate([0, 1, 0, 1, 1], 1)]
        self.assertIsNone(onset(rows[:-1]))
        self.assertEqual(onset(rows), 4)
        rows[-1]["deaths"] = 1
        self.assertIsNone(onset(rows))

    def test_recompute_reference_verdict(self):
        s = self.example["scans"][-1]
        self.assertEqual(rank(s["search"]), s["selection"])
        self.assertEqual(rank(s["checks"]), s["validation"])
        decision = decide(s["selection"],s["validation"])
        self.assertEqual(decision, s["decision"])
        self.assertEqual(decision["action"], "reserve")
        self.assertEqual(interval(10, 10)["wilson95_pct"], [72.2,100])
        self.assertFalse({t["order_seed"] for t in s["search"]} &
                         {t["order_seed"] for t in s["checks"]})
        for trial_data in s["checks"] + s["search"]:
            for arm in trial_data["arms"].values():
                self.assertEqual(sum(arm["series"]), arm["shortfalls"])
                self.assertLessEqual(arm["spent"], self.example["config"]["support_budget"])

    def test_reject_harm_and_weak_evidence(self):
        s = self.example["scans"][0]
        self.assertEqual(decide(s["selection"],rank(s["checks"][:2]))["action"], "shock")
        for trial_data in s["checks"]:
            trial_data["arms"]["reserve"]["health_deaths"] += 1
        verdict = decide(s["selection"], rank(s["checks"]))
        self.assertEqual(verdict["action"], "shock")
        self.assertIn("mortality", verdict["reason"])

    def test_controls_and_routes(self):
        client = TestClient(app,base_url="http://127.0.0.1:8790")
        self.assertEqual(client.get("/world").status_code,404)
        for path in ("/","/rehoboam","/futures"):
            page = client.get(path)
            self.assertEqual(page.status_code, 200)
            self.assertNotIn('href="/world"', page.text)
        cfg = replace(self.config,shock="none",ticks=6)
        body = dict(config=asdict(cfg),draws=3,checks=1,horizon=3)
        url = "/api/rehoboam/watch"
        self.assertEqual(client.post(url,json=body,headers={"Origin":"https://other.invalid"}).status_code,403)
        for extra in ({"draws":True},{"checks":13},{"horizon":0},{"unknown":1}):
            self.assertEqual(client.post(url,json={**body,**extra}).status_code,422)
        result = client.post(url,json=body).json()
        self.assertEqual(result, watch(cfg,3,1,3))
        self.assertEqual(result["status"], "clear")
        self.assertEqual(result["scans"], [])

    def test_two_endings_and_controls(self):
        controls = json.loads((ROOT / "rehoboam_examples/controls.json").read_text())
        brief = controls["brief"]
        self.assertTrue(brief["same_observations"] and brief["same_trials"])
        self.assertEqual(brief["status"], "alert")
        self.assertIsNone(brief["audit"]["first_shortfall"])
        for k in ("quiet", "trade"):
            self.assertEqual(controls[k]["status"], "clear")
            self.assertIsNone(controls[k]["audit"]["onset"])

    def test_export_contract(self):
        for key, action in [('trade', 'supply'), ('dry', 'shock')]:
            case = json.loads((ROOT / f'rehoboam_examples/contract-{key}.json').read_text())
            scan = case["scans"][-1]
            self.assertTrue(case["keep_exports"])
            self.assertEqual(len(scan["checks"]), 10)
            for trial_data in scan["checks"] + scan["search"]:
                self.assertEqual(set(trial_data["arms"]), {"cash", "supply", "shock"})
            outcome = decide(rank(scan["search"]), rank(scan["checks"]))
            self.assertEqual(outcome, scan["decision"])
            self.assertEqual(outcome["action"], action)
        with self.assertRaises(ValueError):
            watch(self.config, keep_exports="false")

    def test_static_copy(self):
        html = render_watch(True)
        self.assertIn('id="architecture"', html)
        self.assertIn('id="learning"', html)
        for retired in ('#challenge', 'leaderboard', 'rematch', 'can you beat'):
            self.assertNotIn(retired, html.lower())
        self.assertEqual(html,(ROOT / "demo/Rehoboam.html").read_text())
        raw = html.split('id="data">')[1].split('</script>')[0]
        self.assertEqual(json.loads(raw)["case"],self.example)
        self.assertIn("Wilson", json.loads(raw)["guide"])


if __name__ == "__main__":
    unittest.main()
