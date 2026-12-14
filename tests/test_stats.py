"""Check the from-scratch statistics against SciPy/R reference values (flights data)."""
import os
import unittest
from trendlyzer import TimeSeries, stats
from trendlyzer.decomposition import centered_moving_average, decompose, strengths
from trendlyzer.special import chi2_sf, t_two_sided_p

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

    def test_central_tendency(self):
        """Mean, median, mode, trimmed, geometric and harmonic means."""
        v = self.v
        self.assertAlmostEqual(stats.mean(v), 280.2986111, places=6)
        self.assertEqual(stats.median(v), 265.5)
        self.assertEqual(stats.mode(v), (229.0, "exact"))
        self.assertAlmostEqual(stats.trimmed_mean(v, .1), 271.4482759, places=6)
        self.assertAlmostEqual(stats.geometric_mean(v), 255.2327716, places=6)
        self.assertAlmostEqual(stats.harmonic_mean(v), 231.6591134, places=6)
        self.assertEqual(stats.mode([1.5, 2.5, 4.0, 9.0])[1], "binned")

    def test_spread_and_shape(self):
        """Variance, SD, MAD, quartiles, skewness and kurtosis."""
        v = self.v
        self.assertAlmostEqual(stats.variance(v, 1), 14391.9172009, places=4)
        self.assertAlmostEqual(stats.stdev(v, 1), 119.9663, places=4)
        self.assertEqual(stats.mad(v), 90.0)
        self.assertEqual((stats.quantile(v, .25), stats.quantile(v, .75)), (180.0, 360.5))
        self.assertAlmostEqual(stats.skewness(v), 0.5770682, places=6)
        self.assertAlmostEqual(stats.kurtosis(v), -0.3937722, places=6)

    def test_autocorrelation(self):
        """ACF, PACF and Ljung-Box agree with direct computation; period 12 is found."""
        r = stats.acf(self.v, 24)
        self.assertAlmostEqual(r[1], 0.9480473, places=6)
        self.assertAlmostEqual(r[12], 0.7603950, places=6)
        p = stats.pacf(r)
        self.assertAlmostEqual(p[2], -0.2294219, places=6)
        self.assertAlmostEqual(p[13], -0.5397, places=3)
        q, pv = stats.ljung_box(r, 144, 24)
        self.assertAlmostEqual(q, 1606.0838, places=3)
        self.assertLess(pv, 1e-10)
        self.assertEqual(stats.detect_period(self.v), 12)
        self.assertIsNone(stats.detect_period(list(range(1, 40))))   # pure trend, no season

    def test_distributions(self):
        """p-value helpers match SciPy."""
        self.assertAlmostEqual(t_two_sided_p(2.1, 17), 0.05095985, places=7)
        self.assertAlmostEqual(chi2_sf(31.2, 24), 0.1480993, places=7)
        self.assertAlmostEqual(chi2_sf(5, 2), 0.082085, places=6)

    def test_regression(self):
        """OLS slope, standard error, R2 and confidence interval."""
        lr = stats.linear_regression(list(self.s.index), self.v)
        self.assertAlmostEqual(lr["slope"], 2.6571839, places=6)
        self.assertAlmostEqual(lr["se"], 0.0923325, places=6)
        self.assertAlmostEqual(lr["r2"], 0.8536382, places=6)
        self.assertAlmostEqual(lr["ci"][0], 2.4746601, places=5)
        exact = stats.linear_regression([1, 2, 3, 4], [3, 5, 7, 9])
        self.assertAlmostEqual(exact["slope"], 2)
        self.assertAlmostEqual(exact["r2"], 1)

    def test_mann_kendall(self):
        """Tau-b and Sen's slope match SciPy; seasonal test is also significant."""
        mk = stats.mann_kendall(self.v, list(self.s.index))
        self.assertEqual(mk["S"], 8327)
        self.assertAlmostEqual(mk["tau"], 0.8098232, places=6)
        self.assertAlmostEqual(mk["sen_slope"], 2.4512163, places=6)
        self.assertEqual(mk["verdict"], "increasing")
        seasonal = stats.mann_kendall(self.v, list(self.s.index), 12)
        self.assertEqual(seasonal["S"], 784)
        self.assertEqual(stats.mann_kendall([5] * 10, list(range(10)))["verdict"], "no significant trend")
        self.assertEqual(stats.mann_kendall(list(range(10, 0, -1)), list(range(10)))["verdict"], "decreasing")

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
        ft, fs = strengths(mul)
        self.assertGreater(ft, 0.9)
        self.assertGreater(fs, 0.9)
        with self.assertRaises(ValueError):
            decompose(self.v[:20], 12)
        with self.assertRaises(ValueError):
            decompose([1, -1] * 20, 2, "multiplicative")


if __name__ == "__main__":
    unittest.main()
