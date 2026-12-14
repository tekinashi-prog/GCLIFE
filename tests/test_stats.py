"""Check the from-scratch statistics against SciPy/R reference values (flights data)."""
import os
import unittest
from trendlyzer import TimeSeries, stats
from trendlyzer.stats import centered_moving_average, decompose

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "flights.csv")


def flights():
    """Load the seaborn flights data as a labelled TimeSeries."""
    return TimeSeries.from_csv(DATA, "passengers", label_columns=("year", "month"))


class StatsTests(unittest.TestCase):
    """Reference values come from numpy, scipy and R's decompose()."""

    @classmethod
    def setUpClass(cls):
        """Load the series once."""
        cls.s = flights()
        cls.v = list(cls.s.values)

    def test_csv_loading(self):
        """The CSV has 144 monthly rows with year-month labels."""
        self.assertEqual(len(self.s), 144)
        self.assertEqual((self.s.label(0), self.s.label(143)), ("1949-Jan", "1960-Dec"))
        self.assertEqual(sum(self.v), 40363)
        with self.assertRaises(ValueError):
            TimeSeries.from_csv(DATA, "missing")
    def test_adf(self):
        """ADF reproduces the known AirPassengers result; differencing fixes it."""
        r = stats.adf_test(self.v)
        self.assertAlmostEqual(r["stat"], 0.8153689, places=5)
        self.assertEqual((r["lag"], r["nobs"], r["stationary"]), (13, 130, False))
        self.assertTrue(stats.adf_test(stats.diff(stats.diff(self.v, 12)))["stationary"])

    def test_ols_matrix(self):
        """Multiple regression recovers an exact linear relationship."""
        X = [[1, a, b] for a, b in [(1, 0), (2, 1), (3, 0), (4, 3), (5, 2)]]
        y = [1 + 2 * r[1] - r[2] for r in X]
        beta, rss, _ = stats.ols(X, y)
        for got, want in zip(beta, (1, 2, -1)):
            self.assertAlmostEqual(got, want, places=8)
        self.assertAlmostEqual(rss, 0, places=8)
        with self.assertRaises(ValueError):
            stats.ols([[1, 2], [2, 4], [3, 6]], [1, 2, 3])

    def test_decomposition_matches_r(self):
        """Trend and seasonal indices equal R's decompose() on AirPassengers."""
        trend = centered_moving_average(self.v, 12)
        self.assertEqual((trend[:6], trend[-6:]), ([None] * 6, [None] * 6))
        self.assertAlmostEqual(trend[6], 126.7916667, places=6)
        add = decompose(self.v, 12, "additive")
        self.assertAlmostEqual(add["indices"][0], -24.748737, places=5)
        mul = decompose(self.v, 12, "multiplicative")
        for got, want in zip(mul["indices"][:3], (0.9102304, 0.8836253, 1.0073663)):
            self.assertAlmostEqual(got, want, places=6)
        self.assertAlmostEqual(sum(mul["indices"]) / 12, 1.0)
        fs = stats.seasonal_strength(mul)
        self.assertGreater(fs, 0.9)
        with self.assertRaises(ValueError):
            decompose(self.v[:20], 12)
        with self.assertRaises(ValueError):
            decompose([1, -1] * 20, 2, "multiplicative")


if __name__ == "__main__":
    unittest.main()
