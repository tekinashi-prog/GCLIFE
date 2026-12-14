"""Checks for date alignment and exploratory cyclicity."""
import math
import unittest

from trendlyzer import (CyclicityAnalyzer, ExponentialSmoother, MovingAverageSmoother,
                        StatisticsAnalyzer, TimeSeries, TrendAnalyzer, compare_profiles, full_report)


def sample(n, cycle=None):
    """Generate a known trend, yearly seasonality and optional longer oscillation."""
    return TimeSeries([t * 0.2 + 5 * math.sin(math.tau * t / 12)
                       + (8 * math.sin(math.tau * t / cycle) if cycle else 0)
                       for t in range(n)], range(n))


class CycleTests(unittest.TestCase):
    """Separate fixed seasonal patterns from longer swings."""

    def test_known_cycles(self):
        """Recover the planted cycle even in the presence of seasonality."""
        for k in (24, 36, 48):
            with self.subTest(period=k):
                self.assertEqual(CyclicityAnalyzer(12).analyze(sample(264, k)).value, k)

    def test_season_only(self):
        """Annual seasonality plus trend does not imply a longer cycle."""
        self.assertIsNone(CyclicityAnalyzer(12).analyze(sample(264)).value)

    def test_short(self):
        """Insufficient history is reported separately from weak evidence."""
        self.assertIn("Insufficient", CyclicityAnalyzer(12).analyze(sample(48)).details["status"])

    def test_period(self):
        """Reject unsupported season lengths."""
        for p in (1, True, 3.5):
            with self.assertRaises(ValueError):
                CyclicityAnalyzer(p)


class ProfileTests(unittest.TestCase):
    """Compare transformed series over matching dates."""

    def setUp(self):
        """Use a simple sequence with predictable slopes and averages."""
        self.series = TimeSeries(range(1, 9), range(10, 18))
        self.methods = [("MA", MovingAverageSmoother(3)), ("Identity", ExponentialSmoother(1))]

    def test_overlap(self):
        """Both means use the last six dates."""
        r = compare_profiles(self.series, self.methods, 4)
        self.assertEqual(r.details["index"], list(range(12, 18)))
        self.assertEqual([p["Mean"] for p in r.details["profiles"]], [4.5, 5.5])
        self.assertIsNone(r.details["profiles"][0]["Flags"])

    def test_custom(self):
        """User-defined analyzer columns preserve order."""
        r = compare_profiles(self.series, self.methods, 4,
                             {"Direction": TrendAnalyzer(), "Average": StatisticsAnalyzer()})
        self.assertEqual(r.tables[0].rows[0], ["MA", "upward", 4.5])

    def test_invalid(self):
        """Avoid empty or duplicate rows and single-date comparisons."""
        for methods in ([], self.methods * 2, [("Long", MovingAverageSmoother(8))]):
            with self.assertRaises(ValueError):
                compare_profiles(self.series, methods, 4)

    def test_report(self):
        """The default comparison has exactly three rows and eight metrics."""
        tables = {t.title: t for t in full_report(sample(120), 12).tables}
        self.assertIn("Longer cycles beyond seasonality", tables)
        table = tables["Analyzer results by smoother"]
        self.assertEqual((len(table.rows), len(table.headers) - 1), (3, 8))
