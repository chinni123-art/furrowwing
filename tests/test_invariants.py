"""Synthetic software checks. These do not estimate field accuracy."""
import random
import unittest

import numpy as np

import fieldpair as fp


class MapChecks(unittest.TestCase):
    def test_partial_blocks_use_only_observed_cells(self):
        # With 11 x 13 cells the edge blocks contain 30, 10 and 3 samples.
        t = np.full((11, 13), 27.0)
        t[:10, 10:] = 32.0
        t[10:, :10] = 31.0
        t[10:, 10:] = [27, 37, 38]
        zones, scores, meta = fp.analyze(t, air=32)
        self.assertEqual(scores.shape, t.shape)
        self.assertAlmostEqual(meta["wet_c"], 27)
        self.assertAlmostEqual(meta["dry_c"], 37)
        np.testing.assert_allclose(scores[-1, -3:], [0, 1, 1])
        self.assertEqual(len(zones), 4)
        self.assertEqual(
            {(z["zone_row"], z["zone_col"]): z["stress"] for z in zones},
            {(1, 1): 0.0, (1, 2): 0.5, (2, 1): 0.4, (2, 2): 0.67},
        )

    def test_translation_and_grid_scale_preserve_relative_scores(self):
        t = fp.simulate_field(rows=17, cols=39)
        _, a, first = fp.analyze(t, air=32, cell_m=1)
        _, b, second = fp.analyze(t - 8, air=24, cell_m=7.5)
        np.testing.assert_allclose(a, b, atol=1e-12)
        self.assertAlmostEqual(first["spread_c"], second["spread_c"])

    def test_reject_empty_ragged_nonfinite_or_unscaled_grids(self):
        for grid in ([], [[]], [28, 29], [[[29]]], [[29], [27, 29]], [[np.inf]], [[np.nan]]):
            with self.subTest(grid=grid), self.assertRaises(ValueError):
                fp.analyze(grid)
        for params in (dict(air=np.inf), dict(cell_m=0), dict(cell_m=-1), dict(cell_m=np.nan)):
            with self.subTest(params=params), self.assertRaises(ValueError):
                fp.analyze([[28.0]], **params)

    def test_invalid_reference_blocks_approved_jobs(self):
        # The wet and dry references coincide, so normalization is undefined.
        zones, raw, meta = fp.analyze(np.full((10, 20), 37.0), air=32)
        self.assertIsNone(raw)
        self.assertTrue(meta["hold"])
        self.assertEqual(fp.plan(zones, meta, fp.JOBS, fp.MODEL)["status"], "REVIEW")

    def test_widespread_heat_cannot_be_overridden_by_sample_approvals(self):
        for offset in (-1.0, 0.0):
            # At offset -1 the median is exactly 2°C above air.
            with self.subTest(offset=offset):
                zones, _, meta = fp.analyze(fp.mixed_hot_field() + offset)
                self.assertGreater(meta["spread_c"], 1)
                self.assertTrue(meta["hold"])
                self.assertEqual(fp.plan(zones, meta, fp.JOBS, fp.MODEL)["status"], "REVIEW")


class ScheduleChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zones, _, cls.meta = fp.analyze(fp.simulate_field())

    def schedule(self, jobs, **changes):
        return fp.plan(self.zones, self.meta, jobs, {**fp.MODEL, **changes})

    def test_exact_decimal_deadline_and_real_overrun(self):
        # Decimal hours 0.2 + 0.1 must be accepted as meeting 0.3 hours.
        a = dict(fp.JOBS[0], volume_m3=7.2, due_h=0.2)
        b = dict(fp.JOBS[1], volume_m3=3.6, due_h=0.3, cleared_h=0.0)
        result = self.schedule([a, b], overlap_verified=False)
        self.assertEqual(result["status"], "SEQUENTIAL")
        self.assertAlmostEqual(result["plan"]["b_finish_h"], 0.3)
        b["due_h"] -= 1 / 3600  # One second late must still fail.
        self.assertEqual(self.schedule([a, b])["status"], "REVIEW")

    def test_approval_is_explicit_and_independent_of_truthiness(self):
        for consent in (False, 1, "true", None):
            with self.subTest(consent=consent):
                jobs = [fp.JOBS[0], dict(fp.JOBS[1], approved=consent)]
                result = self.schedule(jobs)
                self.assertEqual(result["status"], "REVIEW")
                self.assertNotIn("plan", result)

    def test_reject_invalid_order_fields(self):
        for changes in (dict(row=True), dict(col=2.0), dict(volume_m3=False),
                        dict(volume_m3=-3), dict(due_h=0), dict(cleared_h=-0.1)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.schedule([dict(fp.JOBS[0], **changes), fp.JOBS[1]])

    def test_equipment_gap_can_be_more_restrictive_than_clearance(self):
        result = self.schedule(fp.JOBS, start_gap_min=150)
        self.assertEqual(result["status"], "OVERLAP")
        self.assertAlmostEqual(result["plan"]["a_only_h"], 2.5)
        self.assertAlmostEqual(result["plan"]["overlap_h"], 1.5)
        self.assertEqual(self.schedule(fp.JOBS, start_gap_min=245)["status"], "REVIEW")

    def test_seeded_mass_time_and_fuel_balances(self):
        # Vary both orders, deadlines, clearance, startup gap and pump profile.
        # Reconstruct each balance from the three phases, independently of the
        # algorithm that selects how many hours both pumps run together.
        rng = random.Random(7049)
        seen = set()
        for i in range(256):
            q = rng.uniform(3, 25)
            paired_q = q * rng.uniform(0.4, 1)
            a, b = rng.uniform(0.5, 8), rng.uniform(0.5, 8)
            first = dict(fp.JOBS[0], volume_m3=3.6 * q * a, due_h=a + rng.uniform(0.1, 2))
            second = dict(fp.JOBS[1], volume_m3=3.6 * q * b, due_h=a + b + 0.5,
                          cleared_h=rng.uniform(0, a * 0.9))
            gap = rng.uniform(1, 25)
            solo_fuel = rng.uniform(2, 6)
            paired_fuel = rng.uniform(1.1, 1.7) * solo_fuel
            verified = i % 5 != 0
            margin = rng.uniform(0, 0.5)
            with self.subTest(case=i):
                result = self.schedule(
                    [second, first], single_flow_lps=q, paired_flow_lps=paired_q,
                    start_gap_min=gap, single_fuel_lph=solo_fuel, paired_fuel_lph=paired_fuel,
                    overlap_verified=verified, min_gain_l=margin,
                )
                seen.add(result["status"])
                self.assertIn(result["status"], {"SEQUENTIAL", "OVERLAP"})
                p = result["plan"]
                x, both, y = p["a_only_h"], p["overlap_h"], p["b_only_h"]
                self.assertGreaterEqual(min(x, both, y), 0)
                self.assertGreaterEqual(x + 1e-8, max(gap / 60, second["cleared_h"]))
                self.assertLessEqual(x + both, first["due_h"] + 1e-8)
                self.assertLessEqual(x + both + y, second["due_h"] + 1e-8)
                self.assertAlmostEqual(3.6 * (q * x + paired_q * both), first["volume_m3"])
                self.assertAlmostEqual(3.6 * (q * y + paired_q * both), second["volume_m3"])
                fuel = (x + y) * solo_fuel + both * paired_fuel
                self.assertAlmostEqual(p["loaded_fuel_l"], fuel)
                self.assertAlmostEqual(result["saved_l"], (a + b) * solo_fuel - fuel)
                if result["status"] == "OVERLAP":
                    self.assertTrue(verified)
                    self.assertGreater(both, 0)
                    self.assertGreater(result["saved_l"], margin)
                else:
                    self.assertEqual(both, 0)
                    self.assertAlmostEqual(result["saved_l"], 0)
        self.assertEqual(seen, {"SEQUENTIAL", "OVERLAP"})
