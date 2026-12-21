import unittest
from rehoboam.calibration import replay, summary


class CalibrationTests(unittest.TestCase):
    def test_outcome_cannot_change_own_prediction(self):
        cases = [dict(seed=i, forecasts=[1, 2, 3], onset=3) for i in range(3)]
        initial = replay(cases, 1)
        cases[1]['onset'] = None
        changed = replay(cases, 1)
        self.assertEqual(initial['losses']['raw'], 0)
        self.assertEqual(changed['losses']['raw'], .5)
        for key in ('base', 'corrected'):
            for i in range(2):
                self.assertEqual(initial['rows'][i][key], changed['rows'][i][key])
            self.assertLess(changed['rows'][2][key], initial['rows'][2][key])

    def test_bins_and_evaluation(self):
        report = summary()
        self.assertEqual(sum(n for n, hits in report['counts']),
                         report['evaluated'] + report['warmup'])
        for loss in report['losses'].values():
            self.assertTrue(0 <= loss <= 1)
