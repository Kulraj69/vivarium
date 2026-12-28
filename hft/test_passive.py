import unittest
from depth import quote
from passive import Session,attempt,evaluate,MS

def event(t,kind=1,side=1,price=1000000,size=0,bq=10,aq=2,ap=1010000,bp=1000000,second=True):
    # depth two fixture, second price one dollar away
    bids=[(bp/10000,bq)]+([(bp/10000-1,4)] if second else [])
    asks=[(ap/10000,aq)]+([(ap/10000+1,3)] if second else [])
    cells=(ap,aq,bp,bq,ap+10000,3 if second else 0,bp-10000,4 if second else 0)
    return quote(t*MS,bids,asks),kind,123,size,price,side,cells

class PassiveTests(unittest.TestCase):
    def test_fifo_and_partials(self):
        s=Session([event(0),event(1,4,size=8),event(2,2,size=10),
                   event(3,5,size=100),event(4,4,size=5),event(5,4,size=2)],2)
        full=attempt(s,0,5,5,1,1000000,10,"displayed")
        optimistic=attempt(s,0,5,5,1,1000000,10,"zero")
        self.assertEqual((full["filled"],full["closed"]),(5,5))
        self.assertEqual(optimistic["filled"],10)
        self.assertLess(full["net"],full["gross"])

    def test_post_only_rejection(self):
        s=Session([event(0),event(1,bp=1010000,ap=1020000)],2)
        self.assertEqual(attempt(s,0,1,1,1,1010000,5,"displayed")["status"],"marketable")
        self.assertEqual(attempt(s,0,1,1,1,980000,5,"displayed")["status"],"missing_level")

    def test_sell_side_direction_and_depth_walk(self):
        s=Session([event(0),event(1,4,side=-1,price=1010000,size=7)],2)
        r=attempt(s,0,1,1,-1,1010000,6,"zero")
        self.assertEqual((r["filled"],r["closed"]),(6,5))
        self.assertEqual(r["notional"],5050000)
        self.assertEqual(r["gross"],-30000)

    def test_visibility_censor(self):
        s=Session([event(0),event(1,bp=1030000,ap=1040000),
                   event(2,4,price=1000000,size=100)],2)
        r=attempt(s,0,2,2,1,1000000,10,"zero")
        self.assertTrue(r["censored"])
        self.assertEqual(r["filled"],0)

    def test_matched_grid_and_order_delay(self):
        events=[event(t,4 if t%100==25 else 1,size=100) for t in range(0,3500,25)]
        s=Session(events,2)
        r=evaluate(s,10)
        self.assertGreater(r["matched"],0)
        self.assertEqual(len(r["results"]),12)
        for row in r["results"]:
            self.assertEqual(row["signals"],row["accepted"]+row["marketable"]+row["missing_level"])
            self.assertLessEqual(row["closed_shares"],row["filled_shares"])

if __name__=="__main__": unittest.main()
