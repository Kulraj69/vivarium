import unittest
from io import StringIO
from evaluate import evaluate


class EvaluationTests(unittest.TestCase):
    def test_delayed_asof_and_equal_timestamp_order(self):
        text='seq,ns,mid_e4,micro_e4\n1,0,10000,10050\n2,1000000000,10100,10100\n3,1000000000,10200,10250\n4,1100000000,10300,10300\n5,2000000000,10400,10400\n'
        out=evaluate(StringIO(text))
        self.assertEqual(out['matched'],1)
        self.assertEqual(out['results'][0]['mid_mae_cents'],1)
        self.assertEqual(out['results'][0]['micro_mae_cents'],.5)
        self.assertEqual(out['results'][1]['mid_mae_cents'],3)
        self.assertEqual(out['results'][-1]['mid_mae_cents'],4)
        with self.assertRaises(ValueError):
            evaluate(StringIO(text.replace('3,1000000000','3,999999999')))

    def test_skip_empty_or_stale(self):
        with self.assertRaises(ValueError):
            evaluate(StringIO('seq,ns,mid_e4,micro_e4\n'))
        blank='seq,ns,mid_e4,micro_e4\n1,0,50,40\n2,20000000000,50,60\n'
        self.assertGreater(evaluate(StringIO(blank))['skipped'],0)
