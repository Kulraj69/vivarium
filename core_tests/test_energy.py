from copy import deepcopy
from datetime import datetime, timedelta, timezone
import math
import unittest

from rehoboam.energy import VERSION, advance, fit, replay, report
from rehoboam.energy_sources import CATALOG, normalize
from rehoboam.live import InvalidFeed
from rehoboam.stress import advance as publish


class EnergyTests(unittest.TestCase):
    def setUp(self):
        self.end = datetime(2026, 12, 18, tzinfo=timezone.utc)
        self.now = int(self.end.timestamp())+6*86400
        obs = [((self.end+timedelta(weeks=i)).date(), 79+7*math.sin(i/3)) for i in range(-279,1)]
        self.base = publish('energy', {'rows':[]}, obs, self.now-600, 'brent')
        self.series = {k:{d.isoformat():v*(1+i) for d,v in obs} for i,k in enumerate(CATALOG)}
        self.meta = {k:{'digest':k} for k in self.series}
        self.ledger = dict(version=VERSION,arms={})

    def update(self, offset=0):
        return advance(self.ledger,self.base,self.meta,self.series,self.now+offset)

    def test_repeated_checks_settlement_and_revision(self):
        first = deepcopy(self.update())
        self.assertEqual(report(first)['arms']['flows']['replay']['n'],104)
        for arm in first['arms'].values():
            self.assertEqual(arm['rows'][0]['control'],self.base['rows'][0]['p'])
            self.assertTrue(0<arm['rows'][0]['candidate']<1)
        self.series['cushing']['2026-12-18'] *= 2
        self.assertEqual(first['arms']['storage']['rows'],self.update(5)['arms']['storage']['rows'])
        self.base['rows'][0].update(y=1,actual=111,resolved=self.now+25*86400,resolution_hash='a')
        self.series.clear()
        settled = self.update(26*86400)
        self.assertEqual(report(settled)['arms']['storage']['live']['n'],1)
        self.base['rows'][0].update(y=0,actual=85)
        self.assertEqual(self.update(27*86400)['arms']['storage']['rows'][0]['actual'],111)

    def test_missing_source_isolated_and_no_late_issue(self):
        del self.series['us']
        ledger = self.update()
        self.assertFalse(ledger['arms']['storage']['rows'])
        self.assertEqual(len(ledger['arms']['flows']['rows']),1)
        self.series['us'] = self.series['cushing']
        self.assertFalse(self.update(15*86400)['arms']['storage']['rows'])

    def test_future_changes_do_not_rewrite_replay(self):
        a = self.update()['arms']['flows']['replay']
        self.series['wti']['2026-12-18'] = 10000
        history = self.base['history']
        history[-1][1] += 500
        b = replay(history,fit(history,self.series,'flows'))
        self.assertEqual(a[:-1],b[:-1])
        self.assertEqual(a[-1]['candidate'],b[-1]['candidate'])

    def test_mismatched_brent_and_clock(self):
        self.base['rows'][0]['p'] = .01
        self.assertFalse(self.update()['arms']['storage']['rows'])
        with self.assertRaises(InvalidFeed):
            self.update(-1)

    def test_headers_dates_and_conflicts(self):
        today = self.end.date()+timedelta(days=6)
        rows = [[],['',CATALOG['us'].code],['','Weekly stocks']]+[
            [self.end+timedelta(weeks=i),100] for i in range(-279,1)]
        self.assertEqual(len(normalize('us',{'Data 1':rows},today)),280)
        for extra in [[self.end, 3], [self.end, float('inf')],[self.end+timedelta(days=7),2]]:
            with self.assertRaises(InvalidFeed):
                normalize('us',{'Data 1':rows+[extra]},today)
        daily = [['observation_date','DGS10'], ['2026-12-21','4.1'],['2026-12-22','.'],['2026-12-23','4.2']]
        self.assertEqual(len(normalize('yield10',{'csv':daily},today)),2)
        with self.assertRaises(InvalidFeed):
            normalize('dollar',{'csv':daily},today)
