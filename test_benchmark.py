import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmark import measure, write_csv


class BenchmarkTests(unittest.TestCase):
    def test_probe_averages_for_colliding_keys(self):
        # All three strings have the same polynomial hash at base 37.
        results = measure(["a~", "bY"], ["c4"])
        expected_misses = (
            ("Separate Chaining", 2.0),
            ("Linear Probing", 3.0),
            ("Quadratic Probing", 3.0),
        )
        for result, (method, average_miss_probes) in zip(results, expected_misses, strict=True):
            with self.subTest(method=method):
                self.assertEqual(result.method, method)
                self.assertEqual(result.inserted, 2)
                self.assertEqual(result.failed, 0)
                self.assertEqual(result.max_length, 2)
                self.assertEqual(result.average_hit_probes, 1.5)
                self.assertEqual(result.average_miss_probes, average_miss_probes)

    def test_csv_exports_search_metrics(self):
        results = measure(["a~", "bY"], ["c4"])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            write_csv(path, [("sample", 2, result) for result in results])
            with path.open(newline="", encoding="utf-8") as file:
                rows = list(csv.reader(file))

        self.assertEqual(rows[0], [
            "target", "target_keys", "method", "inserted", "load", "max_length",
            "average_hit_probes", "average_miss_probes", "failed",
        ])
        self.assertEqual(
            rows[1:],
            [
                ["sample", "2", result.method, "2", str(result.load), "2", "1.5",
                 str(result.average_miss_probes), "0"]
                for result in results
            ],
        )


if __name__ == "__main__":
    unittest.main()
