"""Command-line, packaged-demo and regression checks for FurrowWing."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import build_demo
import fieldpair as fp

ROOT = Path(__file__).resolve().parent


class IntegrationTests(unittest.TestCase):
    def run_cli(self, *args, expected=0):
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, str(ROOT / "fieldpair.py"), *args, "--out", folder],
                capture_output=True, text=True, cwd=ROOT, timeout=60,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            report = Path(folder) / "report.json"
            if expected != 0:
                self.assertFalse(report.exists())
                return
            obj = json.loads(report.read_text(encoding="utf-8"))
            self.assertEqual((Path(folder) / "raw_stress.png").is_file(), obj["valid_map"])
            self.assertEqual((Path(folder) / "zone_flags.csv").is_file(), obj["valid_map"])
            return obj

    def test_csv_without_jobs_never_inherits_demo_approval(self):
        report = self.run_cli("--readings", "examples/canopy.csv", "--air-temp", "32")
        self.assertEqual(report["jobs"], [])
        self.assertEqual(report["result"]["status"], "REVIEW")

    def test_csv_with_orders_reproduces_reduced_flow(self):
        report = self.run_cli(
            "--readings", "examples/canopy.csv", "--air-temp", "32",
            "--settings", "examples/settings.json", "--pair-flow", "8",
        )
        self.assertAlmostEqual(report["result"]["saved_l"], 1.45)

    def test_require_air_temperature_and_valid_flow(self):
        self.run_cli("--readings", "examples/canopy.csv", expected=2)
        self.run_cli("--pair-flow", "nan", expected=2)

    def test_demo_agrees_with_model(self):
        text = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(text, build_demo.build(), "Rebuild index.html with python build_demo.py")
        states = json.loads(text.split("const SCHEDULES=",1)[1].split(";",1)[0])
        self.assertEqual(len(states), 918)
        for key, result in states.items():
            q, delay, ready = map(int, key.split('/'))
            a, shared, b, fuel, saved, pct, energy, co2 = result
            self.assertTrue(min(a, shared, b) >= 0)
            self.assertAlmostEqual(36*a + .36*q*shared, 144, places=5)
            self.assertAlmostEqual(36*b + .36*q*shared, 108, places=5)
            self.assertLessEqual(a + shared, 4.5+1e-7)
            self.assertLessEqual(a + shared + b, 7+1e-7)
            self.assertGreaterEqual(a+1e-7, max(delay/2, 1/60))
            self.assertAlmostEqual(fuel, (a+b)*2.8 + shared*3.9, places=6)
            self.assertAlmostEqual(saved, 19.6-fuel)
            self.assertAlmostEqual(pct, saved*100/19.6, places=6)
            self.assertAlmostEqual(energy, 5*(a+b)+shared*10, places=6)
            self.assertAlmostEqual(co2, saved*fp.CO2_PER_L, places=6)
            if not ready:
                self.assertEqual(shared, 0)

    def test_reuse_does_not_mix_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / "zone_flags.csv"
            old.write_bytes(b"existing")
            result = subprocess.run([sys.executable, str(ROOT / "fieldpair.py"), "--out", tmp],
                                    capture_output=True, text=True, cwd=ROOT, timeout=60)
            self.assertEqual(result.returncode, 2)
            self.assertIn("fresh --out directory", result.stderr)
            self.assertEqual(old.read_bytes(), b"existing")
            self.assertFalse((Path(tmp)/"report.json").exists())

    def test_ambiguous_or_infeasible_conditions(self):
        zones, _, meta = fp.analyze(fp.simulate_field())
        for inputs in ([fp.JOBS[0]] * 2, [dict(fp.JOBS[0], cleared_h=2), fp.JOBS[1]]):
            self.assertEqual(fp.plan(zones, meta, inputs, fp.MODEL)["status"], "REVIEW")
        for kwargs in ({"overlap_verified": "yes"}, {"single_kw": 0}, {"single_fuel_lph": -2}):
            with self.assertRaises(ValueError):
                fp.plan(zones, meta, fp.JOBS, dict(fp.MODEL, **kwargs))
        borderline = fp.plan(zones, meta, fp.JOBS, dict(fp.MODEL, min_gain_l=5.1))
        self.assertEqual(borderline["status"], "SEQUENTIAL")


if __name__ == "__main__":
    unittest.main()
