import json
import unittest
from dataclasses import asdict, replace
from pathlib import Path
from statistics import median

from vivarium_core.projections import compare, continuation, ARMS
from vivarium_core.projection_ui import render
from vivarium_core.rehoboam import Civilization, RehoboamConfig

ROOT = Path(__file__).resolve().parents[1]


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = RehoboamConfig(population=12, districts=2, ticks=20, checkpoint=3,
                                  shock_start=6, shock_end=19, shock_pct=100,
                                  support_budget=45)

    def test_matched_histories_and_reproducibility(self):
        root = Civilization(self.cfg)
        root.run(self.cfg.checkpoint)
        snap = root.snapshot()
        result = compare(self.cfg, 2, root)
        self.assertEqual(result, compare(self.cfg, 2))
        self.assertEqual(snap, root.snapshot())
        self.assertEqual(result["checkpoint_sha256"], snap["sha256"])
        self.assertEqual(len(set(r["order_seed"] for r in result["samples"])), 2)
        for sample in result["samples"]:
            for arm in sample["arms"].values():
                self.assertLessEqual(arm["spent"], self.cfg.support_budget)
                for key, values in arm["series"].items():
                    self.assertEqual(values[:5], sample["arms"]["baseline"]["series"][key][:5])
                    self.assertEqual(values[:3], [r[key] for r in root.history])

    def test_conditional_snapshot_resume(self):
        w = Civilization(self.cfg)
        w.run(self.cfg.checkpoint)
        b = continuation(w, 2, "supply")
        b.run(8)
        resumed = Civilization.restore(b.snapshot())
        resumed.run()
        b.run()
        self.assertEqual(b.snapshot(), resumed.snapshot())

    def test_supply_moves_existing_inventory_and_charges_freight(self):
        w = Civilization(self.cfg)
        w.run(self.cfg.checkpoint)
        b = continuation(w, 0, "supply")
        b.tick = self.cfg.shock_start
        a = b.agents["0"]
        a["stock"]["water"] = 0
        vendor = b.firms["1"]
        vendor["stock"]["water"] = 9
        vendor["price"] = 3
        before = b.resource_totals()
        money, public, outside = b.money_total(), b.public, b.outside
        b.emergency_supply(a)
        self.assertEqual(a["stock"]["water"], 1)
        self.assertEqual(vendor["stock"]["water"], 8)
        self.assertEqual(b.resource_totals(), before)
        self.assertEqual(b.money_total(), money)
        self.assertEqual(public-b.public, 4)
        self.assertEqual(b.outside-outside, 1)

    def test_zero_budget_and_no_shock(self):
        for cfg in (replace(self.cfg,support_budget=0), replace(self.cfg,shock="none")):
            result = compare(cfg,1)
            arms = result["samples"][0]["arms"]
            for arm in ("supply","cash"):
                self.assertEqual(arms[arm]["event_hash"], arms["shock"]["event_hash"])
                self.assertEqual(arms[arm]["spent"], 0)

    def test_saved_fixture_matches_legacy_and_paired_stats(self):
        ref = ROOT / "rehoboam_examples"
        result = json.loads((ref/"comparison.json").read_text())
        old = json.loads((ref/"reference-summary.json").read_text())
        self.assertEqual(result["checkpoint_sha256"], old["checkpoint_sha256"])
        for key in ("cash","supply"):
            deltas = [s["arms"]["shock"]["shortfalls"]-s["arms"][key]["shortfalls"]
                      for s in result["samples"]]
            summary = result["summary"][key]
            self.assertEqual(summary["avoided"], [min(deltas),median(deltas),max(deltas)])
            self.assertEqual(sum(summary[k] for k in ("improved","worse","ties")),result["draws"])
        for key in ("baseline","shock","cash"):
            old_key = "response" if key == "cash" else key
            arm = result["samples"][0]["arms"][key]
            self.assertEqual(arm["shortfalls"], old["branches"][old_key]["shortfall_epochs"])
            self.assertEqual(arm["end"], old["branches"][old_key]["final_population"])

    def test_api_and_portable_report(self):
        from fastapi.testclient import TestClient
        from vivarium_core.api import app
        client=TestClient(app, base_url="http://localhost:8790")
        route="/api/rehoboam/compare"
        body={"config":asdict(self.cfg),"draws":1}
        self.assertEqual(client.post(route,json=body,headers={"Origin":"https://invalid.example"}).status_code,403)
        self.assertEqual(client.post(route,json={**body,"draws":9}).status_code,422)
        for path in ("/","/rehoboam","/world","/economy","/cognition"):
            self.assertEqual(client.get(path).status_code,200)
        data=client.post(route,json=body).json()
        self.assertEqual(data,compare(self.cfg,1))
        page=render(data,True)
        self.assertIn('data-portable="true"',page)
        self.assertNotIn("__PROJECTION__",page)
        self.assertEqual(data,json.loads(page.split('id="reference">')[1].split('</script>')[0]))

    def test_guard_limits(self):
        for draws in (0,31,True):
            with self.assertRaises(ValueError):
                compare(self.cfg,draws)
        with self.assertRaises(ValueError):
            compare(replace(self.cfg, model_mode="ollama"))
        with self.assertRaises(ValueError):
            compare(replace(self.cfg,shock_start=21,shock_end=22))

if __name__ == "__main__":
    unittest.main()
