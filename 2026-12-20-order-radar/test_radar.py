import unittest

import numpy as np

from radar import drift, experiment, metrics, periods, simulate, top
from report import render


class Tests(unittest.TestCase):
    def test_time(self):
        groups = periods(30003)
        np.testing.assert_array_equal(np.concatenate([np.arange(30003)[g] for g in groups]),
                                      np.arange(30003))

    def test_seed(self):
        x, y = simulate(500)
        a, b = simulate(500)
        np.testing.assert_array_equal(x, a)
        np.testing.assert_array_equal(y, b)
        self.assertTrue(np.isfinite(x).all())

    def test_budget(self):
        self.assertEqual(top([.3, .9, .9, .8], .5).tolist(), [1, 2])
        for f in [-1, 0, 2]:
            with self.assertRaises(ValueError):
                top([1], f)

    def test_perfect(self):
        y = np.array([0, 1, 0, 0])
        m = metrics(y, y.astype(float))
        self.assertEqual((m["AP"], m["Brier"], m["hits"]), (1, 0, 1))

    def test_shift(self):
        x = np.arange(100)
        self.assertAlmostEqual(drift(x, x), 0)
        self.assertGreater(drift(x, x + 50), 0)

    def test_escape(self):
        self.assertNotIn("</script><img", render({"x": "</script><img>"}))

    def test_pipeline(self):
        result = experiment()
        rows = result["rows"]
        self.assertEqual(len(rows), 600)
        scores = np.array([o["score"] for o in rows])
        self.assertTrue(np.all(np.diff(scores) <= 0))
        self.assertTrue(np.all((scores >= 0) & (scores <= 1)))
        self.assertEqual(result["metrics"]["Order Radar"]["hits"],
                         sum(o["label"] for o in rows[:300]))
        self.assertEqual(len(set(o["order"] for o in rows)), 600)
        self.assertTrue(all(o["order"] > 24000 for o in rows))


if __name__ == "__main__":
    unittest.main()
