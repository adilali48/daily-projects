import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import numpy as np

import gridcast as g


class GridTests(unittest.TestCase):
    def test_no_future_readings(self):
        start, y = g.simulate()
        targets = np.arange(480, 504)
        before = g.features(start, y, targets)
        y[480:] = 10000
        np.testing.assert_array_equal(before, g.features(start, y, targets))
        np.testing.assert_array_equal(before, g.features(start, y[:480], targets))

    def test_lag_alignment(self):
        row = g.features(datetime(2026, 1, 2, 23), np.arange(300.), [169])[0]
        self.assertEqual(tuple(row[2:7]), (5, 1, 145, 121, 1))
        self.assertEqual(row[7], np.mean(np.arange(122, 146)))

    def test_horizon(self):
        start, y = g.simulate()
        for t in (167, len(y) + 24):
            with self.assertRaises(ValueError):
                g.features(start, y, [t])

    def test_finite_sample_quantile(self):
        y = np.arange(10.)
        self.assertEqual(g.correction(y, y * 0, y * 0, .2), 8)
        self.assertEqual(g.correction(y, y - 1, y + 1), 0)

    def test_reject_bad_series(self):
        start, y = g.simulate()
        with self.assertRaises(ValueError):
            g.run(start, y[:100])
        for invalid in (-1, np.nan, np.inf):
            y[20] = invalid
            with self.assertRaises(ValueError):
                g.run(start, y)

    def test_gaps_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "readings.csv"
            for hour in (0, 1, 2):
                path.write_text("timestamp,mw\n2025-01-01T00:00:00,15\n"
                                f"2025-01-01T0{hour}:00:00,20\n")
                if hour == 1:
                    self.assertEqual(g.read_csv(path)[1].tolist(), [15, 20])
                else:
                    with self.assertRaises(ValueError):
                        g.read_csv(path)

    def test_end_to_end(self):
        scores, forecast = g.run(*g.simulate())
        self.assertEqual(forecast.shape, (24, 3))
        self.assertTrue(np.all(np.isfinite(forecast)))
        self.assertTrue(np.all(forecast >= 0))
        self.assertTrue(np.all(np.diff(forecast, axis=1) >= 0))
        self.assertGreaterEqual(scores["coverage"], scores["raw_coverage"])
        self.assertAlmostEqual(np.mean(scores["weekly_coverage"]), scores["coverage"])
        self.assertLess(scores["model_mae"], scores["weekly_mae"])


if __name__ == "__main__":
    unittest.main()
