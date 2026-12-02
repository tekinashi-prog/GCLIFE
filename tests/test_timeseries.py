"""Unit tests for the TimeSeries class."""
import unittest
from dataclasses import FrozenInstanceError

from trendlyzer import TimeSeries


class Reading(float):
    """A float subclass, like the number types used by NumPy and pandas."""


class TimeSeriesTests(unittest.TestCase):
    """Exercise TimeSeries through its public interface."""

    def setUp(self):
        """Use five days of cafe sales as a common fixture."""
        self.sales = TimeSeries([10, 12, 14, 16, 18], range(1, 6))

    def test_indexing(self):
        """Support negative positions, slices and out-of-range errors."""
        self.assertEqual(self.sales[-1], 18)
        self.assertEqual(self.sales[1:3], (12, 14))
        with self.assertRaises(IndexError):
            self.sales[10]

    def test_iteration(self):
        """Loop over readings in order."""
        self.assertEqual(list(self.sales), [10, 12, 14, 16, 18])

    def test_immutable(self):
        """Prevent changes after creation."""
        with self.assertRaises(AttributeError):
            self.sales.values = (1,)
        with self.assertRaises(FrozenInstanceError):
            self.sales._values = (1,)

    def test_repr(self):
        """Show readings and times."""
        self.assertEqual(repr(TimeSeries([1], [1])),
                         "TimeSeries(values=(1,), index=(1,))")

    def test_equality(self):
        """Compare readings and times, and ignore other types."""
        self.assertEqual(self.sales, TimeSeries([10, 12, 14, 16, 18], range(1, 6)))
        self.assertNotEqual(self.sales, TimeSeries([10, 12, 14, 16, 19], range(1, 6)))
        self.assertNotEqual(self.sales, TimeSeries([10, 12, 14, 16, 18], range(2, 7)))
        self.assertNotEqual(self.sales, 5)

    def test_number_types(self):
        """Accept float subclasses but reject booleans and text."""
        self.assertEqual(len(TimeSeries([Reading(1.5), 2], [1, 2])), 2)
        for bad in ([True, 1], ["a", 1]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TimeSeries(bad, [1, 2])

    def test_error_messages(self):
        """Give a separate message for empty and mismatched input."""
        with self.assertRaisesRegex(ValueError, "at least one reading"):
            TimeSeries([], [])
        with self.assertRaisesRegex(ValueError, "one time for each reading"):
            TimeSeries([1, 2], [1])


if __name__ == "__main__":
    unittest.main()
