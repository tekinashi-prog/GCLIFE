"""Regression checks for the reference project."""
import unittest
from trendlyzer import (TimeSeries, StatisticsAnalyzer, TrendAnalyzer, AnomalyAnalyzer,
                        MovingAverageSmoother, ExponentialSmoother, AnalysisPipeline)


class TrendlyzerTests(unittest.TestCase):
    """Exercise each module through its public interface."""

    def setUp(self):
        """Use five days of cafe sales as a common fixture."""
        self.sales = TimeSeries([10, 12, 14, 16, 18], range(1, 6))

    def test_container(self):
        """Check position, equality, size and readable representation."""
        self.assertEqual(self.sales[0], 10)
        self.assertEqual(len(self.sales), 5)
        self.assertEqual(self.sales, TimeSeries(self.sales.values, self.sales.index))
        self.assertIn("TimeSeries", repr(self.sales))

    def test_invalid_series(self):
        """Reject empty, irregular, reversed, mismatched or nonfinite data."""
        for v, t in [([], []), ([1, 2, 3], [1, 3, 4]), ([1, 2], [2, 1]),
                     ([1], []), ([float("nan")], [1])]:
            with self.subTest(v=v, t=t), self.assertRaises(ValueError):
                TimeSeries(v, t)

    def test_smoothers(self):
        """Check each smoothing rule and its timestamps."""
        self.assertEqual(MovingAverageSmoother(3).smooth(self.sales),
                         TimeSeries([12, 14, 16], [3, 4, 5]))
        self.assertEqual(ExponentialSmoother().smooth(self.sales),
                         TimeSeries([10, 11, 12.5, 14.25, 16.125], range(1, 6)))

    def test_bad_parameters(self):
        """Reject invalid smoother and analyzer settings."""
        for cls, arg in [(MovingAverageSmoother, 0), (ExponentialSmoother, 1.1),
                         (TrendAnalyzer, -1), (AnomalyAnalyzer, 0)]:
            with self.subTest(cls=cls), self.assertRaises(ValueError):
                cls(arg)
        with self.assertRaises(ValueError):
            MovingAverageSmoother(6).smooth(self.sales)

    def test_statistics(self):
        """Verify all five reported statistics."""
        r = StatisticsAnalyzer().analyze(self.sales)
        self.assertEqual((r.value, r.details['median'], r.details['min'], r.details['max']),
                         (14, 14, 10, 18))
        self.assertAlmostEqual(r.details['population_sd'], 8**0.5)

    def test_trends(self):
        """Check directions, tolerance boundary and insufficient data."""
        analyzer = TrendAnalyzer()
        self.assertEqual(analyzer.analyze(self.sales).value, "upward")
        self.assertEqual(analyzer.analyze(TimeSeries([9, 5], [2, 4])).details["slope"], -2)
        self.assertEqual(analyzer.analyze(TimeSeries([9, 5], [2, 4])).value, "downward")
        self.assertEqual(TrendAnalyzer(2).analyze(self.sales).value, "stable")
        self.assertEqual(analyzer.analyze(TimeSeries([8], [1])).value, "insufficient data")

    def test_anomalies(self):
        """Detect high and low spikes and handle constant data."""
        analyzer = AnomalyAnalyzer()
        self.assertEqual(analyzer.analyze(TimeSeries([8, 8], [1, 2])).value, 0)
        for spike in [100, -100]:
            r = analyzer.analyze(TimeSeries([10]*11+[spike], range(1, 13)))
            self.assertEqual(r.value, 1)
            self.assertEqual(r.details["flags"][0]["time"], 12)

    def test_pipeline(self):
        """Verify original-data analysis and independent smoothing in one run."""
        p = AnalysisPipeline(self.sales, [StatisticsAnalyzer(), TrendAnalyzer()],
                             MovingAverageSmoother(3))
        self.assertEqual([r.value for r in p.run()], [14, "upward", (12, 14, 16)])
        self.assertIn("upward", p.summary())
        self.assertEqual(p.run()[0].to_dict()["label"], "Mean")
