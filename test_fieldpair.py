"""Run from this directory with python -m unittest -v."""
import copy
import unittest
import numpy as np
import fieldpair as f


class TestFieldPair(unittest.TestCase):
    def setUp(self):
        self.zones, _, self.meta = f.analyze(f.simulate_field())
        self.jobs = copy.deepcopy(f.JOBS)

    def run_plan(self, q=10, **settings):
        return f.plan(self.zones, self.meta, self.jobs, {**f.MODEL, 'paired_flow_lps': q, **settings})

    def test_actual_mapper(self):
        self.assertEqual(len(self.zones), 24)
        self.assertEqual([(z['zone_row'], z['zone_col'], z['stress'], z['area_m2']) for z in self.zones if z['status'] != 'BELOW FLAG'], [(2, 2, .59, 40000), (3, 5, .44, 40000)])
        self.assertAlmostEqual(self.meta['wet_c'], 27.4817035160)
        # Scale changes the area but should leave the stress values unchanged.
        original, _, _ = f.analyze(f.simulate_field(), cell_m=1.0)
        self.assertEqual([z['area_m2'] for z in original if z['status'] != 'BELOW FLAG'], [100, 100])

    def test_documented_miss(self):
        for t in [f.hot_field(), f.hot_field() + np.linspace(-.1, .1, 60)]:
            zones, raw, meta = f.analyze(t)
            self.assertTrue(all(z['status'] == 'BELOW FLAG' for z in zones))
            self.assertLess(raw.max(), .3)
            self.assertTrue(meta['hold'])
            self.assertEqual(f.plan(zones, meta, self.jobs, f.MODEL)['status'], 'REVIEW')

    def test_mixed_heat_missed_locally_but_caught_globally(self):
        zones, raw, meta = f.analyze(f.mixed_hot_field())
        self.assertEqual(meta['spread_c'], 1.5)
        self.assertTrue(meta['hold'])
        self.assertEqual([z['stress'] for z in zones if z['status'] != 'BELOW FLAG'], [.75, .75])
        self.assertEqual(sum(z['status'] == 'BELOW FLAG' for z in zones), 22)
        self.assertEqual(f.plan(zones, meta, [], f.MODEL)['status'], 'REVIEW')

    def test_reference_range(self):
        zones, raw, meta = f.analyze(f.hot_field() + 2)
        self.assertIsNone(raw)
        self.assertTrue(meta['hold'])
        self.assertFalse(zones)
        with self.assertRaises(ValueError):
            f.analyze([[np.nan]])

    def test_nominal(self):
        r = self.run_plan()
        self.assertAlmostEqual(r['saved_l'], 5.1)
        self.assertAlmostEqual(r['plan']['loaded_fuel_l'], 14.5)
        self.assertAlmostEqual(r['plan']['ac_kwh'], 35)
        self.assertAlmostEqual(r['base']['ac_kwh'], 35)
        self.assertAlmostEqual(r['avoided_direct_co2_kg'], 13.728757389)
        self.assertAlmostEqual(r['plan']['a_only_h'], 1)
        self.assertAlmostEqual(r['plan']['overlap_h'], 3)
        self.assertAlmostEqual(r['flow_break_even_lps'], 6.964285714)

    def test_partial(self):
        r = self.run_plan(8)
        self.assertAlmostEqual(r['plan']['overlap_h'], 2.5)
        self.assertAlmostEqual(r['plan']['loaded_fuel_l'], 18.15)
        self.assertAlmostEqual(r['plan']['a_finish_h'], 4.5)
        self.assertAlmostEqual(r['plan']['b_finish_h'], 5.5)
        self.assertAlmostEqual(r['plan']['ac_kwh'], 40)
        self.assertAlmostEqual(r['maximum_overlap_comparison']['a_finish_h'], 4.75)

    def test_decline(self):
        r = self.run_plan(6.5)
        self.assertEqual(r['status'], 'SEQUENTIAL')
        self.assertAlmostEqual(r['maximum_overlap_comparison']['loaded_fuel_l'], 20.8)
        self.assertEqual(self.run_plan(10, overlap_verified=False)['status'], 'SEQUENTIAL')
        self.assertEqual(self.run_plan(7)['status'], 'SEQUENTIAL')

    def test_order_and_confirmation(self):
        self.jobs.reverse()
        self.assertEqual(self.run_plan()['a']['row'], 2)
        self.jobs[0]['cleared_h'] = 2
        self.assertAlmostEqual(self.run_plan()['saved_l'], 3.4)
        self.jobs[0]['approved'] = False
        self.assertEqual(self.run_plan()['status'], 'REVIEW')
        self.jobs[0]['approved'] = True
        self.jobs[0]['due_h'] = 5.0
        self.assertEqual(self.run_plan()['status'], 'REVIEW')

    def test_invalid_inputs(self):
        for q in [0, -1, float('nan'), float('inf')]:
            with self.assertRaises(ValueError):
                self.run_plan(q)
        self.assertEqual(self.run_plan(11)['status'], 'REVIEW')
        self.jobs[1]['col'] = 6
        self.assertEqual(self.run_plan()['status'], 'REVIEW')

    def test_water_balance_deadlines_and_minimum_fuel(self):
        # Compare the formula against a dense, independent time grid.
        for q in np.linspace(5, 10, 51):
            for deadline in [4, 4.25, 4.5, 5, 6]:
                for check in [0, 1, 2, 3, 4]:
                    self.jobs[0]['due_h'] = deadline
                    self.jobs[1]['cleared_h'] = check
                    r = self.run_plan(float(q))
                    p = r['plan']
                    self.assertTrue(p['passed_windows_and_equipment'])
                    self.assertAlmostEqual(p['a_delivered_m3'], 144)
                    self.assertAlmostEqual(p['b_delivered_m3'], 108)
                    self.assertLessEqual(p['loaded_fuel_l'], 19.6 + 1.e-8)
                    x = np.arange(0, 6.001, .001)
                    a = (144 - 3.6 * q * x) / 36
                    b = (108 - 3.6 * q * x) / 36
                    ok = ((a >= max(1 / 60, check) - 1.e-8) & (b >= -1.e-8) &
                        (a + x <= deadline + 1.e-8) & (a + b + x <= 7 + 1.e-8))
                    lowest = np.min((2.8 * (a + b) + 3.9 * x)[ok])
                    if r['status'] == 'SEQUENTIAL':
                        self.assertLessEqual(19.6 - lowest, .250001)
                    else:
                        self.assertLessEqual(abs(lowest - p['loaded_fuel_l']), .00171)

if __name__ == '__main__':
    unittest.main()
