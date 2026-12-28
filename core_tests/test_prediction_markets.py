import json
from datetime import datetime,timezone,timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from rehoboam.prediction_markets import normalize,outcome,iso,topic,PROVIDERS
from rehoboam.market_ledger import refresh,enrich,comparable

NOW=datetime(2026,12,27,12,tzinfo=timezone.utc)
def poly():
    return dict(id="123",question="Will inflation exceed 3%?",endDate=iso(NOW+timedelta(days=2)),outcomes='["No","Yes"]',
                outcomePrices='["0.6","0.4"]',active=True,closed=False,acceptingOrders=True,description="Official CPI definition",bestBid=.3,bestAsk=.4)
def kalshi():
    return dict(ticker="CPI-1",title="Will inflation exceed 3%?",market_type="binary",status="active",
                close_time=iso(NOW+timedelta(days=2)),yes_bid_dollars=".4",yes_ask_dollars=".5",rules_primary="CPI definition")
def manifold():
    return dict(id="ABC",question="Will inflation exceed 3%?",outcomeType="BINARY",closeTime=int((NOW+timedelta(days=2)).timestamp()*1000),
                isResolved=False,probability=.3,description="CPI definition",visibility="public")

class MarketsTests(unittest.TestCase):
    def test_normalization_and_units(self):
        a=normalize("Polymarket",poly(),NOW)
        b=normalize("Kalshi",kalshi(),NOW)
        c=normalize("Manifold",manifold(),NOW)
        self.assertEqual([r["probability"] for r in (a,b,c)],[.4,.45,.3])
        self.assertIsNone(a["spread"])
        self.assertEqual(b["spread"],.1)
        self.assertIsNotNone(c["terms_hash"])
        self.assertNotEqual(a["terms_hash"],b["terms_hash"])
    def test_reject_invalid_or_expired(self):
        for patch in (dict(outcomes='["A","B"]'),dict(outcomePrices='["0.7","0.5"]'),dict(closed=True),dict(endDate=iso(NOW)),dict(question="Will an attack affect oil prices?")):
            with self.assertRaises(ValueError): normalize("Polymarket",{**poly(),**patch},NOW)
        with self.assertRaises(ValueError): normalize("Kalshi",{**kalshi(),"yes_bid_dollars":"0"},NOW)
        self.assertIsNone(topic("Who wins NFL?"))
    def test_terminal_resolution(self):
        self.assertEqual(outcome("Polymarket",{**poly(),"closed":True,"umaResolutionStatus":"resolved","outcomePrices":'["0","1"]'}),1)
        self.assertIsNone(outcome("Polymarket",{**poly(),"closed":True,"outcomePrices":'["0","1"]'}))
        self.assertEqual(outcome("Kalshi",{**kalshi(),"status":"finalized","result":"no"}),0)
        self.assertIsNone(outcome("Manifold",{**manifold(),"isResolved":True,"resolution":"MKT"}))
    def test_changes_and_review_gate(self):
        a=normalize("Polymarket",poly(),NOW)
        b={**a,"probability":.7,"observed_at":iso(NOW+timedelta(hours=6))}
        row=enrich([b],[{"markets":[a]}])[0]
        self.assertEqual(row["change_pp"],30)
        self.assertTrue(row["alert"])
        self.assertIsNone(enrich([{**b,"terms_hash":"different"}],[{"markets":[a]}])[0]["change_pp"])
        c=normalize("Kalshi",kalshi(),NOW)
        self.assertEqual(comparable([a,c],[]),[])
        registry=[dict(ids=[a["id"],c["id"]],terms_hashes=[a["terms_hash"],c["terms_hash"]],review_note="same threshold and source")]
        self.assertEqual(comparable([a,c],registry)[0]["gap_pp"],5)
    def test_first_quote_immutable_and_no_backfill(self):
        q=normalize("Polymarket",poly(),NOW)
        def collect(p):
            rows=[q] if p=="Polymarket" else []
            return dict(provider=p,status="ok" if rows else "unavailable",eligible=len(rows),retained=len(rows)),rows
        with TemporaryDirectory() as td:
            root=Path(td)
            first=refresh(root,"1-1","test",[],collector=collect,now=lambda:NOW)
            self.assertEqual(first["locked"],1)
            self.assertEqual(first["resolved"],0)
            with self.assertRaises(ValueError): refresh(root,"1-1","test",[],collector=collect,now=lambda:NOW)
            later=NOW+timedelta(days=3)
            final={**poly(),"closed":True,"umaResolutionStatus":"resolved","outcomePrices":'["0","1"]'}
            second=refresh(root,"2-1","test",[],collector=collect,resolver=lambda p,i:final,now=lambda:later)
            self.assertEqual(second["resolved"],1)
            self.assertAlmostEqual(second["calibration"]["Polymarket"]["brier"],.36)
            self.assertEqual(second["markets"],[])
            self.assertEqual(len(list((root/"snapshots").glob("*.json"))),2)

if __name__=="__main__": unittest.main()
