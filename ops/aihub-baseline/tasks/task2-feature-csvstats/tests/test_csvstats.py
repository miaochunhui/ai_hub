import json
import os
import subprocess
import sys
import tempfile
import unittest

from csvstats import summarize_csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLE = os.path.join(ROOT, "data", "scores.csv")


class SummarizeCsvTests(unittest.TestCase):
    def test_sample(self):
        expected = {
            "age": {"count": 3, "min": 20.0, "max": 40.0, "mean": 30.0},
            "score": {"count": 3, "min": 79.25, "max": 92.0, "mean": 86.58333333333333},
        }
        self.assertEqual(summarize_csv(SAMPLE), expected)

    def test_empty_cells_ignored(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="") as f:
            f.write("id,value,note\n1, 10 ,ok\n2,,n/a\n3, 20.5 ,ok\n")
            path = f.name
        try:
            self.assertEqual(
                summarize_csv(path),
                {
                    "id": {"count": 3, "min": 1.0, "max": 3.0, "mean": 2.0},
                    "value": {"count": 2, "min": 10.0, "max": 20.5, "mean": 15.25},
                },
            )
        finally:
            os.unlink(path)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            summarize_csv(SAMPLE + ".missing")

    def test_cli(self):
        proc = subprocess.run(
            [sys.executable, "-m", "csvstats", SAMPLE],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["age"]["count"], 3)
        self.assertAlmostEqual(data["score"]["mean"], 86.58333333333333)


if __name__ == "__main__":
    unittest.main()
