import copy
import math
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from rehoboam.market_ledger import write,read
from rehoboam.research_release import release,scorecard
from rehoboam.specialists import dist,update
from rehoboam.market_specialists import update as market_update,RULES
from rehoboam.world_intelligence import statcan
import json

NOW=datetime(2026,12,28,12,tzinfo=timezone.utc)
def dates(n,step=1,end=date(2026,12,27)):
    return [end-timedelta(days=step*i) for i in reversed(range(n))]
def source(provider,key,series,unit="index"):
    return dict(provider=provider,sha256="test",status="ok",url="https://example.org",retrieved_at=NOW.isoformat(),
                metrics={key:dict(name=key,unit=unit,kind="observed",status="ok",as_of=max(series).isoformat(),
                    value=series[max(series)],series=[[d.isoformat(),v] for d,v in series.items()])})
def btc():
    return source("Coinbase Exchange","btc",{d:20000+25*i+800*math.sin(i*.3) for i,d in enumerate(dates(250))},"USD")
def canada():
    return {date(y,m,1):100+(y-2010)*2+m*.2 for y in range(2010,2027) for m in range(1,13) if (y,m)<(2026,12)}

class ResearchTests(unittest.TestCase):
    def test_specialist_families(self):
        cases=[
          ("daily","volatility_analog",{d:100+i*.1+math.sin(i*.6)*5 for i,d in enumerate(dates(240))},date(2026,12,29)),
          ("daily","count_predictive",{d:2+i%7 for i,d in enumerate(dates(30))},date(2026,12,29)),
          ("daily","coverage_ar",{d:2+i%7 for i,d in enumerate(dates(50))},date(2026,12,29)),
          ("weekly","claims_ar",{d:200+i%16 for i,d in enumerate(dates(220,7))},date(2027,1,3)),
          ("weekly","inventory_seasonal",{d:1000+i%20 for i,d in enumerate(dates(600,7))},date(2027,1,3)),
          ("monthly","inflation_drift",canada(),date(2027,1,1)),
        ]
        for freq,family,series,target in cases:
            with self.subTest(family=family):
                r=dist(series,target,freq,family)
                self.assertIsNotNone(r)
                self.assertTrue(0<r["p"]<1 and 0<r["baseline_p"]<1)
                self.assertLessEqual(r["low"],r["point"]);self.assertLessEqual(r["point"],r["high"])
    def test_lock_and_resolve(self):
        state={};s=btc();first=update(state,[s],NOW)
        self.assertEqual(len(first["active"]),1)
        r=first["active"][0];self.assertGreater(r["target_date"],NOW.date().isoformat())
        frozen=copy.deepcopy(r)
        s["metrics"]["btc"]["series"][-1][1]+=500
        self.assertEqual(update(state,[s],NOW+timedelta(hours=1))["active"][0],frozen)
        s["metrics"]["btc"]["series"].append([r["target_date"],r["threshold"]+1])
        update(state,[s],NOW+timedelta(days=2))
        self.assertEqual(state["resolutions"][r["id"]]["outcome"],1)
        self.assertEqual(state["locks"][r["id"]],frozen)
        self.assertFalse(update({},[],NOW)["active"])
    def test_market_is_price_blind_and_rules_pinned(self):
        src=source("Statistics Canada","cpi_nsa",canada())
        mid=next(iter(RULES));term=RULES[mid]["hash"]
        q=dict(id=mid,title="Canada CPI",terms_hash=term,observed_at=NOW.isoformat(),close_at="2027-01-30T00:00:00Z",probability=.2)
        ledger=dict(locks={mid:dict(terms_hash=term)},resolutions={})
        a={};p=market_update(a,[src],[q],ledger,NOW)["active"][0]
        q["probability"]=.9
        b=market_update({},[src],[q],ledger,NOW)["active"][0]
        self.assertEqual(p["p"],b["p"]);self.assertNotEqual(p["market_p"],b["market_p"])
        self.assertEqual(market_update(a,[src],[q],ledger,NOW)["active"][0],p)
        q["terms_hash"]="changed"
        self.assertFalse(market_update({},[src],[q],ledger,NOW)["active"])
        self.assertFalse(market_update({},[],[q],ledger,NOW)["active"])
    def test_statcan_parser(self):
        raw=json.dumps([dict(status="SUCCESS",object=dict(vectorId=41690973,productId=18100004,vectorDataPoint=[dict(refPerRaw=d.isoformat(),value=v) for d,v in canada().items()]))]).encode()
        self.assertEqual(statcan(raw,NOW)["cpi_nsa"]["status"],"ok")
    def test_scorecard_and_empty_bins(self):
        l={"a":dict(title="A",p=.8,market_p=.6,issued_at="2026-12-01T00:00:00Z",domain="Economy")}
        self.assertIsNone(scorecard(l,{},"market_p")["metrics"]["brier"])
        r=scorecard(l,{"a":dict(status="scored",outcome=1,observed_at="2026-12-02T00:00:00Z")},"market_p")
        self.assertAlmostEqual(r["metrics"]["brier"],.04);self.assertAlmostEqual(r["metrics"]["benchmark_brier"],.16)
        self.assertEqual(r["metrics"]["n"],1);self.assertIsNone(r["calibration"]["model"][0]["observed_rate"])
    def test_daily_freeze_and_feed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);write(root/"intelligence/ledger.json",dict(locks={},resolutions={}))
            write(root/"markets/forecast-ledger.json",dict(locks={},resolutions={}))
            for stamp,ident in [(NOW,"1-1"),(NOW+timedelta(hours=1),"2-1")]:
                write(root/"intelligence/latest.json",dict(identity=ident,published_at=stamp.isoformat(),run="https://example.org",active=[],source_status=[btc()]))
                write(root/"markets/latest.json",dict(identity=ident,markets=[]))
                r=release(root)
                self.assertEqual(r["daily"]["identity"],"1-1")
                self.assertEqual(r["identity"],ident)
            self.assertTrue((root/"research/daily/feed.atom").exists())
            self.assertEqual(len(read(root/"research/daily/index.json",[])),1)
