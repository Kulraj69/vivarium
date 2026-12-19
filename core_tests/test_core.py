import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from dataclasses import replace
import numpy as np
from vivarium_core.engine import Config, World, digest, run_branches
from vivarium_core.experiments import write_run, verify_run, source_manifest

class CoreTests(unittest.TestCase):
    def config(self,**kw):
        return replace(Config(population=120,districts=4,days=30,shock_day=8,recovery_day=23),**kw)
    def test_conservation_and_snapshot_replay(self):
        w=World(self.config()); w.run(14)
        snapshot=w.snapshot(); w.run()
        r=World.restore(snapshot); r.run()
        self.assertEqual(digest(w.snapshot()),digest(r.snapshot()))
        self.assertTrue(all(x["money_total"]==w.initial_money for x in w.history))
        self.assertLessEqual(w.support_paid,w.config.support_budget)
        self.assertTrue(np.array_equal(w.stock,w.initial_stock+w.produced-w.sold))
    def test_paired_arms_before_shock(self):
        for scenario in ("wage","transport"):
            result=run_branches(self.config(shock=scenario))
            arms=result["branches"]
            self.assertEqual(arms["baseline"]["history"][:7],arms["shock"]["history"][:7])
            self.assertEqual(arms["shock"]["history"][:7],arms["support"]["history"][:7])
            self.assertEqual(len({a["final"]["money_total"] for a in arms.values()}),1)
    def test_no_shock_zero_delta(self):
        arms=run_branches(self.config(shock="none"))["branches"]
        self.assertEqual(arms["baseline"]["history"],arms["shock"]["history"])
        self.assertEqual(arms["shock"]["history"],arms["support"]["history"])
    def test_two_agents_one_job(self):
        w=World(Config(population=8,districts=1,days=2))
        w.job[:]=-1; w.skill[:]=0
        actions=np.full(8,3); actions[:2]=1
        targets=np.zeros(8,dtype=np.int64)
        limits=np.array([1,0]); tie=np.arange(8)
        self.assertEqual(w.resolve_jobs(actions,targets,limits,tie),(1,1,0))
        self.assertEqual(w.job[0],0); self.assertEqual(w.job[1],-1)
        self.assertEqual(w.memory[1],1)
    def test_ledger_rejects_overdraft_without_mutation(self):
        w=World(self.config()); before=w.cash.copy()
        with self.assertRaises(ValueError):
            w._transfer([0,0],[1,2],[int(before[0]),1],"test")
        np.testing.assert_array_equal(w.cash,before)
    def test_invalid_proposals(self):
        w=World(self.config())
        with self.assertRaises(ValueError):
            w.resolve_jobs(np.full(w.n,99),np.zeros(w.n,dtype=int),w.capacity(False),np.arange(w.n))
    def test_budget_and_recovery(self):
        w=World(self.config(support_budget=10,support_daily=100))
        w.run()
        self.assertLessEqual(w.support_paid,10)
        self.assertGreater(w.history[-1]["employed"],w.history[7]["employed"])
    def test_archive_verification_and_exclusive_writer(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"run"
            m=write_run(self.config(),path)
            self.assertEqual(verify_run(path),m)
            with self.assertRaises(FileExistsError): write_run(self.config(),path)
            (path/"summary.json").write_text("{}")
            with self.assertRaises(ValueError): verify_run(path)
    def test_bridge_does_not_mutate_or_leak_agents(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"world.json"
            p.write_text(json.dumps({"version":1,"originalSeed":42,"food":20,"agents":[{"name":"hidden"}]}))
            before=p.read_bytes(); out=source_manifest(p,8)
            self.assertEqual(out["config"]["population"],8)
            self.assertEqual(p.read_bytes(),before); self.assertNotIn("hidden",json.dumps(out))
    def test_validation(self):
        for kw in ({"population":100001},{"shock_pct":101},{"seed":-1},{"policy":"bad"},{"days":True}):
            with self.assertRaises(ValueError): Config(**kw)
    def test_http(self):
        from fastapi.testclient import TestClient
        from vivarium_core.api import app
        cli=TestClient(app)
        self.assertEqual(cli.get("/").status_code,200)
        self.assertEqual(cli.get("/api/config").json()["seed"],42)
        self.assertEqual(cli.post("/api/branches",json={"population":10001}).status_code,422)
        self.assertEqual(cli.post("/api/branches",json={"population":8,"districts":1,"days":2}).status_code,200)
    @unittest.skipUnless(importlib.util.find_spec("mesa"),"Mesa optional dependency unavailable locally")
    def test_mesa(self):
        from vivarium_core.mesa_adapter import VivariumMesaModel
        c=self.config(days=5)
        model=VivariumMesaModel(c)
        while model.running: model.step()
        expected=World(c); expected.run()
        self.assertEqual(digest(model.world.snapshot()),digest(expected.snapshot()))
        frame=model.datacollector.get_model_vars_dataframe()
        self.assertEqual(list(frame["day"]),list(range(6)))
        self.assertTrue(all(frame["money_total"]==expected.initial_money))

if __name__=="__main__": unittest.main()
