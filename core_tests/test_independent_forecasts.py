from copy import deepcopy
from datetime import datetime,timezone,date,timedelta
import unittest
from rehoboam.independent_forecasts import cycle,issue,scores,class_experts,weights,labels
from rehoboam.world_intelligence import metric,fred,wb,coinbase
from rehoboam.native_forecasts import update

NOW=datetime(2026,12,27,12,tzinfo=timezone.utc)
def history():
    return [dict(id=f"Polymarket:{i}",title="Will US inflation rise?",domain="Economy",group=str(i),outcome=int(i%4==0),
                 resolved_at="2025-01-01T00:00:00Z",close_at="2025-01-01T00:00:00Z",terms_hash="x") for i in range(24)]
def quote(p=.7):
    return dict(id="Polymarket:99",title="Will US inflation increase?",domain="Economy",provider="Polymarket",
                probability=p,observed_at="2026-12-27T11:59:00Z",close_at="2027-01-01T00:00:00Z",terms_hash="abc",
                basis="Gamma YES outcome price",endpoint="https://gamma-api.polymarket.com/markets/99")
def market(q):
    return dict(latest=dict(markets=[q]),ledger=dict(locks={q["id"]:q},resolutions={}))
def state(): return dict(schema=1,locks={},resolutions={})

class ForecastTests(unittest.TestCase):
    def test_market_blind(self):
        a,_,_=cycle(state(),market(quote(.02)),[],history(),NOW)
        b,_,_=cycle(state(),market(quote(.98)),[],history(),NOW)
        x=a["locks"]["Polymarket:99"]; y=b["locks"]["Polymarket:99"]
        self.assertEqual(x["p"],y["p"]);self.assertNotEqual(x["market_p"],y["market_p"])
        self.assertLess(x["p"],.5)
    def test_no_labels_abstains(self):
        self.assertIsNone(issue(quote(),[],[],state(),NOW))
    def test_correlated_contracts_not_independent(self):
        rows=history()
        for r in rows: r["group"]="same"
        self.assertIsNone(class_experts(quote(),rows))
    def test_stale_or_terms_changed(self):
        q=quote(); m=market(q);m["ledger"]["locks"][q["id"]]=dict(q,terms_hash="wrong")
        s,rows,skip=cycle(state(),m,[],history(),NOW)
        self.assertFalse(rows);self.assertTrue(skip)
        s,rows,skip=cycle(state(),market(q),[],history(),NOW+timedelta(hours=1))
        self.assertFalse(rows)
    def test_prospective_score_and_no_rewrite(self):
        q=quote();m=market(q)
        s,_,_=cycle(state(),m,[],history(),NOW); frozen=deepcopy(s["locks"])
        m["latest"]["markets"]=[];m["ledger"]["resolutions"][q["id"]]=dict(status="scored",outcome=0,observed_at="2027-01-02T00:00:00Z")
        s,_,_=cycle(s,m,[],history(),NOW+timedelta(days=7))
        self.assertEqual(s["locks"],frozen); self.assertEqual(scores(s["locks"],s["resolutions"])["All"]["n"],1)
        self.assertAlmostEqual(scores(s["locks"],s["resolutions"])["All"]["market_brier"],.49)
        self.assertEqual(weights(s["locks"],s["resolutions"],"Economy","reference_class")[1],1)
    def test_native_lock_and_resolution(self):
        vals=[((NOW.date()-timedelta(days=i)).isoformat(),100-i) for i in range(30,0,-1)]
        m=metric("BTC","USD",vals,NOW,3,min_points=20)
        world=[dict(provider="Coinbase Exchange",sha256="source",metrics={"btc":m})]
        st=state();v=update(st,world,NOW);self.assertEqual(v["locked"],1); p=v["active"][0]
        later=NOW+timedelta(days=3)
        vals.append((p["target_date"],103))
        world[0]["metrics"]["btc"]=metric("BTC","USD",vals,later,3)
        v=update(st,world,later);self.assertEqual(v["settled"],1)
        self.assertEqual(st["native_locks"][p["id"]],p)
    def test_future_observation_refused(self):
        with self.assertRaises(ValueError): metric("t","u",[("2027-01-01",1)],NOW,3)
    def test_provider_timestamp(self):
        world='[{},[{"countryiso3code":"USA","date":"2025","value":2.1}]]'.encode()
        self.assertEqual(wb(world,NOW)["USA"]["value"],2.1)

if __name__=="__main__": unittest.main()
