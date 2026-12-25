import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile
from depth import quote, lobster_depth
from backtest import evaluate,round_trip,direction
from feeds import Book,decode,utc_ns


def q(t,b=99,a=101,bq=9,aq=1):
    return quote(t,[(b,bq)],[(a,aq)])


class DepthTests(unittest.TestCase):
    def test_depth_import_and_alignment(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.zip"
            with ZipFile(p,"w") as z:
                z.writestr("X_message_10.csv","34200.000000001,1,123,2,1010000,1\n")
                z.writestr("X_orderbook_10.csv","1010000,2,990000,3,1020000,4,980000,5\n")
            x=list(lobster_depth(p,2))[0]
            self.assertEqual((x.ns,x.bid,x.ask,x.bid_depth,x.ask_depth),(34200000000001,99,101,8,6))
            with self.assertRaises(ValueError): list(lobster_depth(p,3))

    def test_watermark_never_reorders(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.zip"
            def write(times):
                with ZipFile(p,"w") as z:
                    z.writestr("X_message_1.csv","".join(t+",1,123,2,1010000,1\n" for t in times))
                    z.writestr("X_orderbook_1.csv","1010000,2,990000,3\n"*len(times))
            write(["34200.0000000011","34200.0000000010","34200.000000003"])
            stats={}
            xs=list(lobster_depth(p,1,stats))
            self.assertEqual([x.ns for x in xs],[34200000000002,34200000000002,34200000000003])
            self.assertEqual(stats["subnanosecond_rounded"],1)
            self.assertEqual(stats["regressed_events"],1)
            self.assertEqual(stats["max_regression_ns"],1)
            write(["34200.002","34200.000"])
            with self.assertRaisesRegex(ValueError,"Clock regression"):
                list(lobster_depth(p,1))

    def test_bad_book(self):
        with self.assertRaises(ValueError): q(1,101,101)
        with self.assertRaises(ValueError): quote(1,[(99,1),(100,2)],[(101,1)])
        with self.assertRaises(ValueError): quote(1,[(99,float("inf"))],[(101,1)])

    def test_cross_spread_and_cost(self):
        entry=q(0); exit=q(1)
        for side in (-1,1):
            status,gross,net=round_trip(entry,exit,side,1,.5)
            self.assertEqual(status,"filled")
            self.assertEqual(gross,-200)
            self.assertEqual(net,-201)
        self.assertEqual(round_trip(entry,exit,1,2,0)[0],"entry_rejected")
        self.assertEqual(round_trip(q(0,bq=1,aq=3),exit,-1,1,0)[0],"filled")
        self.assertEqual(round_trip(entry,q(1,bq=.5),1,1,0)[0],"exit_unresolved")

    def test_causal_latency(self):
        # Always bullish. Price jumps exactly 100 ms after each decision.
        quotes=[q(i*10_000_000,b=99+(i%100>=10)*2,a=101+(i%100>=10)*2)
                for i in range(501)]
        result=evaluate(quotes)
        find=lambda f,o:next(r for r in result["results"] if r["policy"]=="l1"
                            and r["horizon_ms"]==100 and r["feed_ms"]==f
                            and r["order_ms"]==o and r["fee_bps"]==0)
        self.assertGreater(result["matched"],0)
        self.assertEqual(find(0,0)["net_bps_per_fill"],0)
        self.assertLess(find(100,100)["net_bps_per_fill"],0)
        self.assertEqual(find(0,0)["signals"],find(100,100)["signals"])

    def test_unresolved_not_free(self):
        quotes=[q(i*10_000_000,bq=9 if i%100<10 else .5,aq=1)
                for i in range(501)]
        r=evaluate(quotes)
        row=next(x for x in r["results"] if x["policy"]=="l1" and x["horizon_ms"]==100
                 and x["fee_bps"]==0 and x["feed_ms"]==x["order_ms"]==0)
        self.assertGreater(row["exit_unresolved"],0)
        self.assertIsNone(row["net_bps_per_grid"])


class FeedTests(unittest.TestCase):
    def kraken_frame(self):
        # independently calculated fixture: asks 101/2, bids 99/3 => "1012993"
        import zlib
        return decode('{"channel":"book","type":"snapshot","data":[{"symbol":"BTC/USD","bids":[{"price":99,"qty":3}],"asks":[{"price":101,"qty":2}],"checksum":'+str(zlib.crc32(b"1012993"))+'}]}')

    def test_kraken_crc(self):
        b=Book("kraken")
        msg=self.kraken_frame()
        self.assertEqual(b.apply(msg,0)[0].bid,99)
        msg["type"]="update"
        msg["data"][0]["asks"]=[{"price":101,"qty":Decimal("1.000")}]
        with self.assertRaisesRegex(ValueError,"CRC"): b.apply(msg,1)

    def test_kraken_decimal_and_truncate(self):
        import zlib
        b=Book("kraken")
        a=self.kraken_frame()
        b.apply(a,0)
        update=decode('{"channel":"book","type":"update","data":[{"symbol":"BTC/USD","asks":[{"price":101,"qty":0},{"price":102.0,"qty":1.00}],"checksum":'+str(zlib.crc32(b"1020100993"))+'}]}')
        self.assertEqual(b.apply(update,1)[0].ask,102)

    def coin(self,seq,kind="snapshot"):
        return dict(channel="l2_data",sequence_num=seq,events=[dict(product_id="BTC-USD",type=kind,
                    updates=[dict(side="bid",price_level="99",new_quantity="4"),
                             dict(side="offer",price_level="101",new_quantity="2")])])
    def test_coinbase_sequence(self):
        b=Book("coinbase")
        b.apply(self.coin(0),1)
        b.apply({"channel":"subscriptions","sequence_num":1},2)
        b.apply(self.coin(2,"update"),3)
        with self.assertRaisesRegex(ValueError,"gap"): b.apply(self.coin(4,"update"),4)

    def test_update_before_snapshot(self):
        with self.assertRaisesRegex(ValueError,"before snapshot"):
            Book("coinbase").apply(self.coin(1,"update"),2)

    def test_clock(self):
        self.assertEqual(utc_ns("1970-01-01T00:00:01.123456789Z"),1123456789)
        self.assertEqual(utc_ns("1970-01-01T00:00:01Z"),1000000000)


if __name__=="__main__":
    unittest.main()
