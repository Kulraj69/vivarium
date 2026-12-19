import io
import json
from dataclasses import asdict,replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np
from vivarium_core.engine import Config,World,digest
from vivarium_core.cognition import CognitiveWorld,CognitionConfig,choose_memory
from vivarium_core.cognition_provider import Decision,OllamaProvider,ReplayProvider,ReplayMismatch
from vivarium_core.cognition_io import archive,verify,cognitive_branches,import_life

class ScriptedProvider:
    """A test fixture, not actual language model inference."""
    def __init__(self,fail=False):self.calls=[];self.fail=fail
    def decide(self,o,h,s):
        self.calls.append((o["day"],o["agent"]))
        if self.fail and len(self.calls)%2==0:raise TimeoutError("fixture")
        return {"status":"accepted","decision":dict(goal="cooperate",economic=o["allowed_economic"][0],
                social="chat" if o["peer"] else "none",reason="Fixture decision",message="Hello."),"tokens":{"eval_count":17}}

class CognitionTests(unittest.TestCase):
    def config(self,**kw):return replace(Config(population=24,districts=2,days=12,shock_day=3,recovery_day=9),**kw)
    def test_offline_memory_goals_social_and_conservation(self):
        w=CognitiveWorld(self.config(),CognitionConfig(memory_limit=6,relation_limit=4))
        w.run()
        self.assertTrue(all(len(s["memory"])==6 and len(s["relations"])<=4 for s in w.states))
        self.assertTrue(all(s["q"] and s["social_q"] for s in w.states))
        self.assertGreater(sum(s["goal_changes"] for s in w.states),0)
        self.assertTrue(any(e["kind"]=="teach" for e in w.social_events))
        self.assertTrue(any(e["kind"]=="help" for e in w.social_events))
        self.assertTrue(all(r["money_total"]==w.initial_money for r in w.history))
        self.assertTrue(all(sum(r["goals"].values())==w.n for r in w.cognitive_history))
        self.assertEqual(sum(e["credits"] for e in w.social_events),sum(r["flows"].get("peer_help",0) for r in w.history))
        self.assertEqual(w.transcript,[])
    def test_exact_offline_checkpoint(self):
        w=CognitiveWorld(self.config());w.run(6);s=w.snapshot();w.run()
        r=CognitiveWorld.restore(s);r.run()
        self.assertEqual(w.snapshot(),r.snapshot())
    def test_model_budget_and_replay_with_failures(self):
        c=self.config();cog=CognitionConfig(mode="ollama",calls_per_day=2,total_calls=7)
        provider=ScriptedProvider(fail=True)
        w=CognitiveWorld(c,cog,provider);w.run(2);snap=w.snapshot();w.run()
        self.assertEqual(len(provider.calls),7)
        self.assertEqual(sum(x["status"]=="fallback" for x in w.transcript),3)
        self.assertEqual(sum(r["model_attempts"] for r in w.cognitive_history),7)
        replay=CognitiveWorld(c,cog,ReplayProvider(w.transcript));replay.run()
        self.assertEqual(replay.snapshot(),w.snapshot())
        resumed=CognitiveWorld.restore(snap,ReplayProvider(w.transcript));resumed.run()
        self.assertEqual(resumed.snapshot(),w.snapshot())
    def test_bad_replay_fails_closed(self):
        c=self.config();cog=CognitionConfig(mode="ollama",calls_per_day=1,total_calls=1)
        with self.assertRaises(ReplayMismatch):CognitiveWorld(c,cog,ReplayProvider([])).step()
    def test_invalid_model_enum_fallback(self):
        class Bad:
            def decide(self,*a):return {"status":"accepted","decision":{"goal":"own world","economic":"mint","social":"none","reason":"x","message":""}}
        w=CognitiveWorld(self.config(),CognitionConfig(mode="ollama",calls_per_day=1,total_calls=1),Bad());w.run()
        self.assertEqual(w.transcript[0]["status"],"fallback")
        w.check()
    def test_ollama_request_and_structured_response(self):
        o={"allowed_economic":["train"],"allowed_social":["none"]}
        def send(req,timeout):
            self.assertEqual(req.full_url,"http://127.0.0.1:11434/api/chat")
            payload=json.loads(req.data)
            self.assertFalse(payload["stream"]);self.assertEqual(payload["format"]["properties"]["economic"]["enum"],["train"])
            self.assertEqual(payload["options"]["seed"],123);self.assertNotIn("tools",payload)
            self.assertEqual(timeout,7)
            return io.BytesIO(json.dumps({"done":True,"message":{"content":json.dumps({"goal":"learn","economic":"train","social":"none","reason":"Study.","message":""})},"eval_count":8}).encode())
        out=OllamaProvider("qwen2.5:3b",7,send=send).decide(o,"hash",123)
        self.assertEqual(out["decision"]["economic"],"train")
        self.assertEqual(out["tokens"]["eval_count"],8)
    def test_illegal_model_text_and_remote_model(self):
        with self.assertRaises(ValueError):OllamaProvider("model:cloud")
        with self.assertRaises(ValueError):Decision.parse({"goal":"career","economic":"work","social":"none","reason":"x"*201,"message":""},{"allowed_economic":["work"],"allowed_social":["none"]})
    def test_two_sided_help_and_reserve(self):
        # Direct fixture: social intent cannot create funds or take from a non-consenting peer.
        w=CognitiveWorld(Config(population=2,districts=1,days=1))
        w.day=1;w._pairs=[(0,1)];w.cash[0]=130;w.cash[1]=0
        w.initial_money=int(w.cash.sum())
        def d(s):return Decision("cooperate","rest",s,"fixture","")
        w._decisions=[d("offer_help"),d("chat")];w.before_market(55)
        self.assertEqual(w.cash[1],0)
        w._decisions=[d("offer_help"),d("request_help")];w.before_market(55)
        self.assertEqual(w.cash[0],110);self.assertEqual(w.cash[1],20)
        self.assertEqual(int(w.cash.sum()),w.initial_money)
    def test_memory_relevance(self):
        mem=[{"day":1,"goal":"learn","peer":3,"importance":5},{"day":8,"goal":"career","peer":4,"importance":1}]
        self.assertEqual(choose_memory(mem,"learn",3,9,1)[0],mem[0])
    def test_archive_and_life_import(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"world.json"
            p.write_text(json.dumps({"version":1,"agents":[{"id":11,"name":"secret","goal":"study","skills":{"farm":12},"mem":[{"type":"Life","text":"secret"}]},{"id":13,"goal":"heal","skills":{}}]}))
            raw=p.read_bytes();w=import_life(p,Config(population=2,districts=1,days=2),CognitionConfig())
            self.assertEqual(w.states[0]["goal"],"learn");self.assertEqual(w.skill[0],3)
            self.assertEqual(w.states[0]["memory"][0]["event_counts"],{"Life":1});self.assertNotIn("secret",json.dumps(w.snapshot()))
            self.assertEqual(p.read_bytes(),raw)
            w.run();out=Path(d)/"run";m=archive(w,out);self.assertEqual(verify(out),m)
            with self.assertRaises(FileExistsError):archive(w,out)
    def test_paired_branches_common_pre_shock(self):
        c=self.config();b=cognitive_branches(c,CognitionConfig())["branches"]
        self.assertEqual(b["baseline"]["history"][:2],b["shock"]["history"][:2])
        self.assertEqual(b["shock"]["history"][:2],b["support"]["history"][:2])
        self.assertEqual(b["shock"]["cognitive_history"][:2],b["support"]["cognitive_history"][:2])
    def test_snapshot_tampering(self):
        w=CognitiveWorld(self.config());w.run(2);s=w.snapshot();s["payload"]["states"][0]["goal"]="career"
        if s["sha256"]==digest(s["payload"]):s["payload"]["states"][0]["goal"]="learn"
        with self.assertRaises(ValueError):CognitiveWorld.restore(s)
    def test_local_ui_and_guard(self):
        from fastapi.testclient import TestClient
        from vivarium_core.api import app
        cli=TestClient(app,base_url="http://127.0.0.1:8790")
        self.assertEqual(cli.get("/cognition").status_code,200)
        config={"population":8,"districts":2,"days":2}
        body={"config":config,"cognition":{"mode":"offline"}}
        self.assertEqual(cli.post("/api/cognition/run",json=body,headers={"origin":"https://example.com"}).status_code,403)
        r=cli.post("/api/cognition/run",json=body)
        self.assertEqual(r.status_code,200);self.assertEqual(len(r.json()["agents"]),8)
        self.assertEqual(cli.post("/api/cognition/run",json={"config":config,"cognition":{"mode":"ollama"}}).status_code,422)

if __name__=="__main__":unittest.main()
