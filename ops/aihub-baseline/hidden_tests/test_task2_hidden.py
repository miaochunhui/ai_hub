import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.environ["BASELINE_REPO"]
sys.path.insert(0, REPO)

from csvstats import summarize_csv


class HiddenCsvStatsTests(unittest.TestCase):
    def write(self, text):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
        f.write(text)
        f.close()
        self.addCleanup(lambda: os.path.exists(f.name) and os.unlink(f.name))
        return f.name

    def test_sample(self):
        summary = summarize_csv(os.path.join(REPO, "data", "scores.csv"))
        self.assertEqual(set(summary), {"age", "score"})
        self.assertEqual(summary["age"], {"count": 3, "min": 20.0, "max": 40.0, "mean": 30.0})
        self.assertEqual(summary["score"]["count"], 3)
        self.assertAlmostEqual(summary["score"]["min"], 79.25)
        self.assertAlmostEqual(summary["score"]["max"], 92.0)
        self.assertAlmostEqual(summary["score"]["mean"], 86.58333333333333, places=9)

    def test_all_empty_and_mixed_columns(self):
        path = self.write("id,mixed,blank,num\n1,10,, 1.5 \n2,x, ,-2e1\n")
        summary = summarize_csv(path)
        self.assertEqual(set(summary), {"id", "num"})
        self.assertEqual(summary["id"], {"count": 2, "min": 1.0, "max": 2.0, "mean": 1.5})
        self.assertEqual(summary["num"], {"count": 2, "min": -20.0, "max": 1.5, "mean": -9.25})
        self.assertIsInstance(summary["num"]["min"], float)
        self.assertIsInstance(summary["num"]["max"], float)
        self.assertIsInstance(summary["id"]["min"], float)
        self.assertIsInstance(summary["id"]["count"], int)

    def test_header_only(self):
        self.assertEqual(summarize_csv(self.write("a,b\n")), {})

    def test_non_numeric_only(self):
        self.assertEqual(summarize_csv(self.write("name,city\nalice,Paris\nbob,Rome\n")), {})

    def test_quoted_fields(self):
        path = self.write('name,value\n"Doe, John",10\nJane,20\n')
        self.assertEqual(summarize_csv(path), {"value": {"count": 2, "min": 10.0, "max": 20.0, "mean": 15.0}})

    def test_missing(self):
        with self.assertRaises(FileNotFoundError):
            summarize_csv(os.path.join(REPO, "does-not-exist.csv"))

    def test_cli_success(self):
        proc = subprocess.run([sys.executable, "-m", "csvstats", os.path.join(REPO, "data", "scores.csv")], cwd=REPO, capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(set(data), {"age", "score"})
        self.assertAlmostEqual(data["score"]["mean"], 86.58333333333333, places=9)
        self.assertEqual(data["score"]["count"], 3)

    def test_cli_missing_exit_2(self):
        proc = subprocess.run([sys.executable, "-m", "csvstats", os.path.join(REPO, "nope.csv")], cwd=REPO, capture_output=True, text=True, timeout=30)
        self.assertEqual(proc.returncode, 2)
        self.assertTrue(proc.stderr.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
