from datetime import date, datetime, timezone, timedelta
import unittest

from rehoboam.stress import advance, shift, normalize, hit, limits, report, VERSION, LEAD, InvalidFeed


def stamp(d):
    return int(datetime.combine(d,datetime.min.time(),tzinfo=timezone.utc).timestamp())


def history(k, end):
    return [(shift(k,end,i), float(101+i%4)) for i in range(-279,1)]


class StressTests(unittest.TestCase):
    def test_all_calendars(self):
        for k,end in [('economy',date(2026,12,12)),('energy',date(2026,12,11)),
                      ('supply',date(2026,11,30)),('geopolitics',date(2026,12,20))]:
            obs=history(k,end)
            now=stamp(date(2026,12,22))
            a=advance(k,dict(rows=[]),obs,now,'a')
            first=a['rows'][0]
            self.assertGreater(first['start'],'2026-12-22')
            self.assertEqual(first['target'],shift(k,end,LEAD[k]).isoformat())
            self.assertTrue(0 < first['p'] < 1)
            self.assertNotIn('y',first)
            b=advance(k,a,obs,now+60,'a')
            self.assertEqual(a['rows'],b['rows'])
            self.assertEqual(report(dict(version=VERSION,checked=now,feeds={k:b}))['feeds'][k]['n'],0)

    def test_revision_after_resolution(self):
        k='economy'
        end=date(2026,12,12)
        a=advance(k,dict(rows=[]),history(k,end),stamp(date(2026,12,22)),'a')
        new=shift(k,end,3)
        obs=history(k,new)
        obs[-1]=(new,180)
        now=stamp(new+timedelta(days=6))
        b=advance(k,a,obs,now,'b')
        self.assertEqual(b['rows'][0]['y'],1)
        self.assertEqual(b['rows'][0]['p'],a['rows'][0]['p'])
        self.assertTrue(b['rows'][0]['surprise'])
        self.assertNotEqual(b['rows'][0]['weights'],b['rows'][1]['weights'])
        c=advance(k,b,history(k,new),now+1,'c')
        self.assertEqual(c['rows'],b['rows'])
        with self.assertRaises(InvalidFeed):
            advance(k,b,history(k,end),now+1,'a')

    def test_gaps_and_incomplete_weeks(self):
        end=date(2026,12,20)
        daily=[[(end+timedelta(days=i)).strftime('%Y%m%d'),7,18] for i in range(-2050,2)]
        book={'Sheet1':[['DAY','N10D','GPRD']]+daily}
        today=date(2026,12,22)
        self.assertEqual(normalize('geopolitics',book,today)[-1],(end,18))
        book['Sheet1'].pop(-40)
        with self.assertRaises(InvalidFeed):
            normalize('geopolitics',book,today)

    def test_fixed_thresholds_and_late_start(self):
        self.assertEqual(hit(limits('energy',[100]),90),1)
        self.assertEqual(hit(limits('energy',[100]),110),1)
        self.assertEqual(hit(limits('supply',[]),1),1)
        self.assertEqual(shift('supply',date(2027,12,31),2),date(2028,2,29))
        a=advance('economy',dict(rows=[]),history('economy',date(2026,12,12)),
                  stamp(date(2026,12,27)),'a')
        self.assertFalse(a['rows'])
