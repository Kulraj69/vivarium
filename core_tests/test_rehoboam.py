import json
import unittest
from dataclasses import replace
from tempfile import TemporaryDirectory
from pathlib import Path
from collections import Counter
from vivarium_core.rehoboam import RehoboamConfig,Civilization,futures,forecast
from vivarium_core.rehoboam_io import import_life,write_run,verify,ensemble
from vivarium_core.cognition_provider import ReplayProvider,ReplayMismatch

class FakeProvider:
    def decide(self,o,h,s):
        return {"status":"accepted","decision":{"goal":"cooperate","economic":o["allowed_economic"][0],
                      "social":"chat" if o["peer"] else "none","reason":"Test fixture","message":"Hello"},"tokens":{"eval_count":5}}

class RehoboamTests(unittest.TestCase):
    def config(self,**kw):
        return replace(RehoboamConfig(population=24,districts=3,ticks=32,population_cap=100,checkpoint=4,shock_start=8,shock_end=22),**kw)
    def test_civilization_lifecycle_invariants(self):
        w=Civilization(RehoboamConfig(ticks=72,checkpoint=8,shock_start=14,shock_end=45));w.run()
        kinds=Counter(x["kind"] for x in w.events)
        for typ in ("birth","death","trade","company_founded","community_founded"):self.assertGreater(kinds[typ],0,typ)
        self.assertGreaterEqual(w.history[-1]["max_generation"],2)
        self.assertTrue(all(row["money"]==w.initial_cash for row in w.history))
        self.assertEqual(w.money_total(),w.initial_cash)
        for k,total in w.resource_totals().items():self.assertEqual(total,w.initial_goods[k]+w.sources[k]-w.sinks[k])
        for a in w.agents.values():
            for p in a["parents"]:self.assertIn(a["id"],w.agents[str(p)]["children"])
            self.assertLessEqual(len(a["memory"]),w.cfg.memory_limit)
    def test_snapshot_replay_and_tampering(self):
        w=Civilization(self.config());w.run(9);checkpoint=w.snapshot();w.run()
        r=Civilization.restore(checkpoint);r.run();self.assertEqual(r.snapshot(),w.snapshot())
        checkpoint["payload"]["public"]+=1
        with self.assertRaises(ValueError):Civilization.restore(checkpoint)
    def test_counterfactual_common_prefix(self):
        r=futures(self.config(),capture=True)
        histories=[b["history"] for b in r["branches"].values()]
        self.assertEqual(histories[0][:7],histories[1][:7]);self.assertEqual(histories[1][:7],histories[2][:7])
        self.assertEqual(len(r["divergence"]),32)
        self.assertTrue(all(len(b["frames"])==32 for b in r["branches"].values()))
        self.assertEqual(len({b["final"]["money"] for b in r["branches"].values()}),1)
    def test_fork_no_past_edit(self):
        w=Civilization(self.config());w.run(9)
        with self.assertRaises(ValueError):w.fork(shock_pct=10)
    def test_birth_conservation_and_estate(self):
        w=Civilization(self.config(population=6,districts=1,population_cap=7));a,b=list(w.agents.values())[:2]
        a["age"]=b["age"]=w.cfg.maturity
        self.assertTrue(w._birth(a,b));child=w.agents["6"];self.assertEqual(child["cash"],24)
        self.assertFalse(w._birth(a,b));money=w.money_total();w._die(a,"test")
        self.assertEqual(w.money_total(),money);self.assertEqual(a["cash"],0);w.check()
    def test_trade_and_resource_bounds(self):
        w=Civilization(self.config())
        a=list(w.agents.values())[0]
        with self.assertRaises(ValueError):w._pay(("agent",a["id"]),("public",0),a["cash"]+1,"test")
        with self.assertRaises(ValueError):w._consume(a["stock"],"food",1)
    def test_model_budget_and_replay(self):
        c=self.config(ticks=8,shock_start=6,shock_end=8,model_mode="ollama",calls_per_tick=2,total_calls=3)
        w=Civilization(c,FakeProvider());w.run(3);s=w.snapshot();w.run()
        self.assertEqual(len(w.transcript),3)
        r=Civilization.restore(s,ReplayProvider(w.transcript));r.run();self.assertEqual(w.snapshot(),r.snapshot())
        full=Civilization(c,ReplayProvider(w.transcript));full.run();self.assertEqual(full.snapshot(),w.snapshot())
        with self.assertRaises(ReplayMismatch):Civilization(c,ReplayProvider([])).step()
    def test_migration_and_archive(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"old.json";p.write_text(json.dumps({"version":1,"food":120,"water":80,"wood":33,
                 "agents":[{"id":i,"skills":{"farm":20},"goal":"farm","health":99,"energy":80,"gen":2,"name":"never imported"} for i in range(4)]}))
            before=p.read_bytes();cfg=self.config(population=4,districts=1,ticks=12,shock_start=8,shock_end=10)
            w=import_life(p,cfg);self.assertEqual(w.districts["0"]["stock"]["food"],120)
            self.assertEqual(w.source["legacy_ids"],[0,1,2,3]);self.assertNotIn("never imported",json.dumps(w.snapshot()))
            r=forecast(w);self.assertEqual(r["source"]["legacy_ids"],[0,1,2,3]);self.assertEqual(p.read_bytes(),before)
            w.run();target=Path(d)/"run";self.assertEqual(write_run(w,target),verify(target))
            (target/"history.json").write_text("{}")
            with self.assertRaises(ValueError):verify(target)
    def test_ensemble(self):
        c=self.config(population=6,districts=1,ticks=10,shock_start=6,shock_end=9)
        r=ensemble(c,2);self.assertEqual(len(r["rows"]),2);self.assertTrue(r["synthetic"])
    def test_main_interface_and_guard(self):
        from fastapi.testclient import TestClient
        from vivarium_core.api import app
        cli=TestClient(app,base_url="http://127.0.0.1:8790")
        self.assertIn("Rehoboam",cli.get("/").text);self.assertEqual(cli.get("/economy").status_code,200)
        config={"population":6,"districts":1,"ticks":8,"checkpoint":2,"shock_start":4,"shock_end":6}
        self.assertEqual(cli.post("/api/rehoboam/forecast",json={"config":config},headers={"origin":"https://example.com"}).status_code,403)
        r=cli.post("/api/rehoboam/forecast",json={"config":config});self.assertEqual(r.status_code,200);self.assertEqual(len(r.json()["branches"]["shock"]["frames"]),8)
if __name__=="__main__":unittest.main()
