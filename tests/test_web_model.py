"""Check the offline app's pure JavaScript model against Python using stock Node."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

import numpy as np

import fieldpair as fp

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


@unittest.skipUnless(NODE, "Node.js is optional for the Python CLI")
class WebModelChecks(unittest.TestCase):
    def js(self, expression, payload):
        script = """
            const Field = require('./web/model.js');
            const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
            function rejects(call) { try { call(); return false; } catch { return true; } }
            process.stdout.write(JSON.stringify(%s));
        """ % expression
        run = subprocess.run(
            [NODE, "-e", script], input=json.dumps(payload, allow_nan=False), cwd=ROOT,
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def compare_map(self, csv, air, cell):
        data = self.js("Field.analyze(Field.parse(input.csv), input.air, input.cell)",
                       dict(csv=csv, air=air, cell=cell))
        t = np.loadtxt(csv.lstrip("\ufeff").splitlines(), delimiter=",", ndmin=2)
        zones, scores, meta = fp.analyze(t, air, cell)
        self.assertEqual(data["grid"], t.tolist())
        for key in ("wet", "dry", "median"):
            self.assertAlmostEqual(data[key], meta[key + "_c"], places=10)
        self.assertEqual(bool(data["hold"]), bool(meta["hold"]))
        self.assertEqual(data["valid"], scores is not None)
        if scores is None:
            self.assertTrue(all(z["score"] is None and not z["flag"] for z in data["zones"]))
            return
        np.testing.assert_allclose(data["scores"], scores, atol=1e-12)
        self.assertEqual(len(zones), len(data["zones"]))
        for py, web in zip(zones, data["zones"]):
            r, c = py["zone_row"] - 1, py["zone_col"] - 1
            self.assertEqual(web["id"], chr(65 + r) + str(c + 1))
            self.assertAlmostEqual(web["area"], py["area_m2"])
            block = np.s_[10*r:10*r+10, 10*c:10*c+10]
            self.assertAlmostEqual(web["mean"], t[block].mean(), places=10)
            self.assertAlmostEqual(web["score"], scores[block].mean(), places=10)
            self.assertEqual(web["priority"].upper(), py["status"])
            self.assertEqual(web["flag"], py["status"] != "BELOW FLAG")
        return data

    def test_included_csvs_match_python(self):
        for name in ("canopy.csv", "hot_field.csv", "mixed_hot.csv"):
            with self.subTest(sample=name):
                self.compare_map((ROOT / "examples" / name).read_text(encoding="utf-8"), 32, 20)

    def test_bom_crlf_partial_zone_and_threshold(self):
        # An 80-cell block exactly at the lower threshold exposes summation noise.
        row = ",".join(["27"] * 10 + ["29.999"] * 10 + ["32"] * 10 + ["3e1"] * 8)
        data = self.compare_map("\ufeff" + (row + "\r\n") * 10, 32, 1.25)
        self.assertEqual([z["priority"] for z in data["zones"]],
                         ["Below flag", "Below flag", "Inspect first", "Inspect"])

    def test_invalid_reference_disables_scores(self):
        self.compare_map("37,37\n37,37", 32, 20)

    def test_reject_malformed_or_oversize_csv_and_invalid_metadata(self):
        invalid = ["", "x,y", "28,29\n30", "28,,29", "28\n\n29", "NaN", "Infinity",
                   "1e309", "-61", "91", "0x20", "28\n" * 201, ",".join(["28"] * 201)]
        rejected = self.js("input.map(csv => rejects(() => Field.parse(csv)))", invalid)
        self.assertEqual(rejected, [True] * len(invalid))
        bad = [[61, 1], [-61, 2], [32, 0], [32, 1001], [None, 20], [32, None]]
        rejected = self.js("input.map(args => rejects(() => Field.analyze([[28]], ...args)))", bad)
        self.assertEqual(rejected, [True] * len(bad))

    def test_gross_volume_and_invalid_arguments(self):
        # 1 hectare at 1 mm net requires 10 cubic metres before losses.
        cases = [[1, 1, 100], [4, 3, 80], [0.5, 2.5, 50], [1, 0, 80],
                 [0, 1, 80], [1, -1, 80], [1, 2, 0], [1, 2, 101], [None, 1, 80]]
        gross = self.js("input.map(args => Field.volume(...args))", cases)
        self.assertEqual(gross, [10, 150, 25, 0, None, None, None, None, None])
