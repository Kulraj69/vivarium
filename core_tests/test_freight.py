import unittest
from datetime import date,datetime,timedelta
from rehoboam.freight import code,parse,replay,update,metrics

class TestFreight(unittest.TestCase):
    def setUp(self):
        self.raw=[[],['',code('NUS')],['','Diesel']]+[
            [datetime(2022,6,13)+timedelta(weeks=i),3+(i%18)/100] for i in range(220)]
        self.obs=self.read()

    def read(self):
        return parse('NUS',{'Data 1':self.raw},date(2027,1,1))

    def test_parser(self):
        for key,value in [(1,'wrong'),(-3,float('nan')),(-1,0)]:
            old=self.raw[key][1]
            self.raw[key][1]=value
            with self.assertRaises(ValueError):
                self.read()
            self.raw[key][1]=old
        del self.raw[-4]
        with self.assertRaises(ValueError):
            self.read()

    def test_no_peeking(self):
        _,rows=replay(self.obs)
        self.assertEqual(len(rows),104)
        for j in [0,50,103]:
            r=rows[j]
            pred,_=replay(self.obs[:len(self.obs)-104+j])
            for key in pred:
                self.assertEqual(pred[key],r[key])
        equal=[(d,4.25) for d,_ in self.obs]
        pred,rows=replay(equal)
        self.assertEqual(pred['rule'],'unchanged')
        self.assertEqual(metrics(rows)['mae'],0)

    def test_first_outcome_and_no_backfill(self):
        def ingest(old,obs,day):
            return update('NUS',old,obs,day+'T16:00:00+00:00','hash')
        day=self.obs[-1][0]
        old=ingest({},self.obs[:-1],self.obs[-2][0])
        self.assertEqual(len(old['issued']),1)
        self.assertEqual(ingest(old,self.obs[:-1],self.obs[-2][0]),old)
        self.assertEqual(ingest({},self.obs[:-1],day)['issued'],[])
        resolved=ingest(old,self.obs,day)
        self.assertEqual(resolved['forward']['n'],1)
        revised=ingest(resolved,self.obs[:-1]+[(day,8.)],day)
        self.assertEqual(revised['issued'],resolved['issued'])
        self.assertNotIn('actual',old['issued'][0])
        with self.assertRaises(ValueError):
            ingest(resolved,self.obs[:-1],day)
