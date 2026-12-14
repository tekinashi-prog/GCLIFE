"""Unit tests for TrendAnalyzer's relative stable band and AnomalyAnalyzer's detectable flag."""
import unittest
from trendlyzer import TimeSeries, TrendAnalyzer, AnomalyAnalyzer


class RelativeTrendTests(unittest.TestCase):
    """Check the relative stable band, including negative and zero means."""

    def test_default_is_absolute(self):
        """The default band is still in reading units."""
        self.assertFalse(TrendAnalyzer().relative)
        big = TimeSeries([5000, 5001, 5002, 5003], range(4))
        self.assertEqual(TrendAnalyzer().analyze(big).value, "upward")

    def test_relative_stable(self):
        """A slope of 1 on readings near 5000 is within a 1% band."""
        big = TimeSeries([5000, 5001, 5002, 5003], range(4))
        analyzer = TrendAnalyzer(0.01, relative=True)
        self.assertTrue(analyzer.relative)
        self.assertEqual(analyzer.analyze(big).value, "stable")

    def test_relative_upward(self):
        """A slope of 2 on readings near 14 is far outside a 1% band."""
        small = TimeSeries([10, 12, 14, 16, 18], range(1, 6))
        self.assertEqual(TrendAnalyzer(0.01, relative=True).analyze(small).value, "upward")

    def test_relative_negative_mean(self):
        """The band uses the size of the mean, so direction is kept."""
        analyzer = TrendAnalyzer(0.01, relative=True)
        flat = TimeSeries([-5000, -5001, -5002, -5003], range(4))
        falling = TimeSeries([-100, -110, -120], range(3))
        rising = TimeSeries([-120, -110, -100], range(3))
        self.assertEqual(analyzer.analyze(flat).value, "stable")
        self.assertEqual(analyzer.analyze(falling).value, "downward")
        self.assertEqual(analyzer.analyze(rising).value, "upward")

    def test_relative_zero_mean_uses_absolute_band(self):
        """A zero mean must not divide by zero; the absolute band applies."""
        centered = TimeSeries([-2, -1, 0, 1, 2], range(5))  # mean 0, slope 1
        self.assertEqual(TrendAnalyzer(0.5, relative=True).analyze(centered).value, "upward")
        self.assertEqual(TrendAnalyzer(2, relative=True).analyze(centered).value, "stable")


class DetectableTests(unittest.TestCase):
    """Check the detectable detail of AnomalyAnalyzer."""

    def test_default_threshold_needs_more_than_ten_readings(self):
        """A z-score cannot pass 3 until there are at least 11 readings."""
        ten = AnomalyAnalyzer().analyze(TimeSeries([10]*9 + [1000], range(10)))
        eleven = AnomalyAnalyzer().analyze(TimeSeries([10]*10 + [1000], range(11)))
        self.assertFalse(ten.details["detectable"])
        self.assertEqual(ten.value, 0)
        self.assertTrue(eleven.details["detectable"])
        self.assertEqual(eleven.value, 1)

    def test_detectable_follows_threshold(self):
        """A lower threshold needs fewer readings (more than threshold**2 + 1)."""
        five = AnomalyAnalyzer(threshold=2).analyze(TimeSeries([10]*4 + [1000], range(5)))
        six = AnomalyAnalyzer(threshold=2).analyze(TimeSeries([10]*5 + [1000], range(6)))
        self.assertFalse(five.details["detectable"])
        self.assertTrue(six.details["detectable"])

    def test_constant_short_series(self):
        """A short constant series has no flags and is not detectable."""
        result = AnomalyAnalyzer().analyze(TimeSeries([8, 8], [1, 2]))
        self.assertEqual(result.value, 0)
        self.assertFalse(result.details["detectable"])


if __name__ == "__main__":
    unittest.main()
