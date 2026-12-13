"""Tests for the extended smoother family and combinations."""
import unittest
from trendlyzer import (TimeSeries, MovingAverageSmoother, WeightedMovingAverageSmoother, ExponentialSmoother,
                        DoubleExponentialSmoother, HoltWintersSmoother, SeasonalNaiveSmoother,
                        ChainedSmoother, BlendedSmoother, DeseasonalizedSmoother, TunedSmoother,
                        compare_smoothers, backtest, forecast_errors)
from test_stats import flights


def seasonal_trend(n=48, period=4):
    """A noiseless series with a linear trend and an additive seasonal pattern."""
    pattern = [5, -3, 2, -4]
    return TimeSeries([100 + 2 * t + pattern[t % period] for t in range(n)], range(1, n + 1))


class SmootherTests(unittest.TestCase):
    """Exercise parameters, outputs, forecasts and error handling."""

    def test_weighted_ma(self):
        """Linear weights favour recent points; bad weights are rejected."""
        s = TimeSeries([10, 20, 30, 40], range(1, 5))
        out = WeightedMovingAverageSmoother(3).smooth(s)
        self.assertAlmostEqual(out.values[0], (10 * 1 + 20 * 2 + 30 * 3) / 6)
        self.assertEqual(out.index, (3, 4))
        for args in [(3, [1, 2]), (3, [0, 0, 0]), (0, None)]:
            with self.assertRaises(ValueError):
                WeightedMovingAverageSmoother(*args)

    def test_running_sum_ma_accuracy(self):
        """The O(n) running-sum average equals a direct average."""
        v = [0.1 * k % 7 for k in range(200)]
        s = TimeSeries(v, range(200))
        out = MovingAverageSmoother(7).smooth(s).values
        for i, got in enumerate(out):
            self.assertAlmostEqual(got, sum(v[i:i + 7]) / 7, places=10)

    def test_holt_exact_on_line(self):
        """Holt tracks and extrapolates a straight line exactly."""
        s = TimeSeries([3 + 2 * t for t in range(20)], range(20))
        f = DoubleExponentialSmoother(0.5, 0.5).forecast(s, 3)
        self.assertEqual(f.index, (20, 21, 22))
        for got, want in zip(f.values, (43, 45, 47)):
            self.assertAlmostEqual(got, want, places=8)
        damped = DoubleExponentialSmoother(0.5, 0.5, 0.8).forecast(s, 3).values
        self.assertLess(damped[2] - damped[0], 4)
        with self.assertRaises(ValueError):
            DoubleExponentialSmoother(0, 0.5)

    def test_holt_winters_exact(self):
        """Holt-Winters repeats a noiseless seasonal-trend series without error."""
        s = seasonal_trend()
        for mode in ("additive",):
            f = HoltWintersSmoother(4, 0.3, 0.1, 0.2, mode).forecast(s, 4)
            for k, got in enumerate(f.values):
                t = 48 + k
                self.assertAlmostEqual(got, 100 + 2 * t + [5, -3, 2, -4][t % 4], places=6)
        mult = TimeSeries([(50 + t) * [1.1, 0.9, 1.2, 0.8][t % 4] for t in range(40)], range(40))
        got = HoltWintersSmoother(4, 0.3, 0.1, 0.2, "multiplicative").forecast(mult, 4).values
        for k, v in enumerate(got):
            # multiplicative start-up values are heuristic, so allow a tiny tolerance
            self.assertAlmostEqual(v, (50 + 40 + k) * [1.1, 0.9, 1.2, 0.8][(40 + k) % 4], delta=0.05)

    def test_holt_winters_validation(self):
        """Short series, nonpositive multiplicative data and bad options raise errors."""
        with self.assertRaises(ValueError):
            HoltWintersSmoother(12).smooth(TimeSeries(range(1, 20), range(19)))
        with self.assertRaises(ValueError):
            HoltWintersSmoother(2, seasonal="multiplicative").smooth(TimeSeries([1, -1, 1, -1, 1], range(5)))
        for kwargs in [dict(period=1), dict(period=4, alpha=2), dict(period=4, seasonal="x")]:
            with self.assertRaises(ValueError):
                HoltWintersSmoother(**kwargs)

    def test_tuning_improves_on_defaults(self):
        """Fitted parameters give lower one-step error than a poor guess."""
        s = flights()
        from trendlyzer.smoothers import _hw_run
        fitted = HoltWintersSmoother.fit(s, 12, "multiplicative")
        sse_fit = _hw_run(s.values, 12, True, *fitted._p)[0]
        sse_bad = _hw_run(s.values, 12, True, 0.9, 0.9, 0.9)[0]
        self.assertLess(sse_fit, sse_bad)
        for p in fitted._p:
            self.assertTrue(0 < p < 1)

    def test_seasonal_naive(self):
        """The benchmark repeats the last season and leaves the data unchanged."""
        s = TimeSeries([1, 2, 3, 4, 5, 6, 7, 8], range(8))
        self.assertEqual(SeasonalNaiveSmoother(4).forecast(s, 6).values, (5, 6, 7, 8, 5, 6))
        self.assertEqual(SeasonalNaiveSmoother(4).smooth(s), s)

    def test_forecast_unsupported_and_steps(self):
        """Invalid horizons are rejected."""
        s = TimeSeries([1, 2, 3, 4], range(4))
        with self.assertRaises(ValueError):
            ExponentialSmoother().forecast(s, 0)
        with self.assertRaises(NotImplementedError):
            from trendlyzer import BaseSmoother

            class Plain(BaseSmoother):
                """A smoother that cannot forecast."""

                def smooth(self, series):
                    """Return the series unchanged."""
                    return series
            Plain().forecast(s, 1)

    def test_chain(self):
        """A chain equals applying the stages manually and forecasts via the last stage."""
        s = flights()
        ma, ema = MovingAverageSmoother(3), ExponentialSmoother(0.4)
        self.assertEqual(ChainedSmoother([ma, ema]).smooth(s), ema.smooth(ma.smooth(s)))
        f = ChainedSmoother([ma, ema]).forecast(s, 3)
        self.assertEqual(f.index, (145, 146, 147))
        self.assertIn(">", ChainedSmoother([ma, ema]).describe())
        with self.assertRaises(ValueError):
            ChainedSmoother([ma])

    def test_blend(self):
        """A 50/50 blend is the mean of its parts on shared time points."""
        s = flights()
        a, b = ExponentialSmoother(0.3), MovingAverageSmoother(3)
        out = BlendedSmoother([a, b]).smooth(s)
        self.assertEqual(out.index, b.smooth(s).index)
        ra, rb = dict(zip(a.smooth(s).index, a.smooth(s).values)), b.smooth(s)
        self.assertAlmostEqual(out.values[5], (ra[rb.index[5]] + rb.values[5]) / 2)
        weighted = BlendedSmoother([a, b], [3, 1]).smooth(s)
        self.assertAlmostEqual(weighted.values[0], (3 * ra[rb.index[0]] + rb.values[0]) / 4)
        with self.assertRaises(ValueError):
            BlendedSmoother([a, b], [1, -1])

    def test_deseasonalized(self):
        """Seasonal adjustment lets a trend-only smoother forecast a seasonal series."""
        s = seasonal_trend()
        f = DeseasonalizedSmoother(DoubleExponentialSmoother(0.5, 0.5), 4, "additive").forecast(s, 4)
        for k, got in enumerate(f.values):
            t = 48 + k
            self.assertAlmostEqual(got, 100 + 2 * t + [5, -3, 2, -4][t % 4], delta=0.5)
        plain = DoubleExponentialSmoother(0.5, 0.5).forecast(s, 4)
        err = lambda fc: sum(abs(g - (100 + 2 * (48 + k) + [5, -3, 2, -4][(48 + k) % 4])) for k, g in enumerate(fc.values))
        self.assertLess(err(f), err(plain))

    def test_tuned_refits_each_series(self):
        """TunedSmoother fits on the data it receives."""
        calls = []

        def factory(series):
            """Record the length of each training series, then fit as usual."""
            calls.append(len(series))
            return ExponentialSmoother.fit(series)
        t = TunedSmoother(factory)
        s = flights()
        t.forecast(s.slice(0, 100), 3)
        t.forecast(s, 3)
        self.assertEqual(calls, [100, 144])
        self.assertIn("EMA", t.describe())

    def test_metrics_and_backtest(self):
        """Error metrics are right and the back-test averages over folds."""
        m = forecast_errors([100, 200], [110, 180])
        self.assertAlmostEqual(m["mae"], 15)
        self.assertAlmostEqual(m["rmse"], (250) ** 0.5)
        self.assertAlmostEqual(m["mape"], 10)
        self.assertAlmostEqual(m["bias"], -5)
        scores, label = backtest(flights(), SeasonalNaiveSmoother(12), 12, 3)
        self.assertEqual(scores["folds"], 3)
        self.assertEqual(label, "SeasonalNaive(12)")

    def test_comparison_ranks_seasonal_models_first(self):
        """On the flights data a seasonal model beats the benchmark and flat smoothers."""
        s = flights()
        cands = [("naive", SeasonalNaiveSmoother(12)), ("MA3", MovingAverageSmoother(3)),
                 ("HW", TunedSmoother(lambda x: HoltWintersSmoother.fit(x, 12, "multiplicative"))),
                 ("Cmb", ChainedSmoother([MovingAverageSmoother(3), lambda x: ExponentialSmoother.fit(x)]))]
        r = compare_smoothers(s, cands, 12, 2)
        names = [n for n, *_ in r.details["ranking"]]
        self.assertEqual(r.value, "HW")
        self.assertLess(names.index("HW"), names.index("naive"))
        self.assertLess(names.index("naive"), names.index("MA3"))
        self.assertEqual(len(r.tables[0].rows), 4)


if __name__ == "__main__":
    unittest.main()
