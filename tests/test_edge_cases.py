"""Tests for awkward data: constant, zero, perfectly repeating, very short or noisy series.

Each case below used to crash the full report with a ZeroDivisionError. They
now either produce a report or stop with a clear ValueError message.
"""
import contextlib
import io
import math
import os
import random
import tempfile
import unittest

from trendlyzer import (DecompositionAnalyzer, HoltWintersSmoother, MovingAverageSmoother,
                        SeasonalNaiveSmoother, TimeSeries, compare_smoothers)
from trendlyzer.__main__ import main
from trendlyzer.decomposition import _share, decompose, strengths
from trendlyzer.workflow import default_candidates, full_report

FLIGHTS = os.path.join(os.path.dirname(__file__), "..", "data", "flights.csv")


def make(values):
    """Return a TimeSeries with the time points 1, 2, 3, ..."""
    return TimeSeries(values, range(1, len(values) + 1))


def report_text(values, period):
    """Build the full report for the values and return it as text."""
    return full_report(make(values), period=period).render()


class AwkwardSeriesTests(unittest.TestCase):
    """The report is built for series that have no variation to measure."""

    def test_constant_series(self):
        """A constant series has no trend or season to measure, and no crash."""
        text = report_text([7.0] * 40, 4)
        self.assertIn("Key findings", text)
        result = DecompositionAnalyzer(4).analyze(make([7.0] * 40))
        self.assertEqual(result.details["trend_strength"], 0.0)
        self.assertEqual(result.details["seasonal_strength"], 0.0)

    def test_all_zero_series(self):
        """A mean of zero makes percentages undefined, so they are shown as n/a."""
        text = report_text([0.0] * 24, 4)
        self.assertIn("CV n/a", text)

    def test_series_with_zeros(self):
        """Zeros rule out the multiplicative model, and the report still builds."""
        values = [max(0, (t % 12) - 3) for t in range(48)]
        self.assertIn("additive", report_text(values, 12))

    def test_perfectly_repeating_series(self):
        """A noise-free repeating pattern has a perfect benchmark; skill is left blank."""
        values = [10 + (t % 12) for t in range(48)]
        self.assertIn("Key findings", report_text(values, 12))

    def test_two_cycles_only(self):
        """Two full cycles are enough to report even if Holt-Winters cannot be back-tested."""
        values = [10 + (t % 12) + 0.5 * t for t in range(24)]
        text = report_text(values, 12)
        self.assertIn("Smoother experiment", text)

    def test_step_change_and_huge_values(self):
        """A jump in level and values near a billion are handled."""
        self.assertIn("Key findings", report_text([10.0] * 24 + [50.0] * 24, 12))
        huge = [1e9 + t * 1e6 + 5e7 * math.sin(2 * math.pi * t / 12) for t in range(48)]
        self.assertIn("Key findings", report_text(huge, 12))


class ClearMessageTests(unittest.TestCase):
    """Problems the data cannot fix are explained in a ValueError."""

    def test_period_longer_than_the_data_allows(self):
        """A period needs two full cycles of readings."""
        with self.assertRaisesRegex(ValueError, "needs at least 24 readings"):
            full_report(make(list(range(1, 19))), period=12)

    def test_no_season_in_a_straight_line(self):
        """When no cycle is found the message says how to continue."""
        with self.assertRaisesRegex(ValueError, "No seasonal period detected"):
            full_report(make([2.0 * t + 3 for t in range(60)]))

    def test_holt_winters_fit_checks_its_data(self):
        """Fitting needs two full seasons, and the multiplicative form needs positive readings."""
        with self.assertRaisesRegex(ValueError, "two full seasons"):
            HoltWintersSmoother.fit(make([1.0] * 12), 12)
        with self.assertRaisesRegex(ValueError, "strictly positive"):
            HoltWintersSmoother.fit(make([1.0, 0.0] * 12), 2, "multiplicative")


class ComponentTests(unittest.TestCase):
    """The pieces that used to divide by zero."""

    def test_share_helper(self):
        """The share of variation is 1 - noise / total, never below 0, and 0 with no variation."""
        self.assertAlmostEqual(_share(0.2, 1.0), 0.8)
        self.assertEqual(_share(2.0, 1.0), 0.0)
        self.assertEqual(_share(0.0, 0.0), 0.0)

    def test_strengths_of_a_constant_series(self):
        """Nothing varies, so both strengths are 0."""
        self.assertEqual(strengths(decompose([5.0] * 12, 4, "additive")), (0.0, 0.0))

    def test_short_training_windows_are_skipped_in_the_back_test(self):
        """Holt-Winters cannot be tuned on one cycle, so its row has no rank instead of a crash."""
        result = compare_smoothers(make([10 + (t % 12) + 0.5 * t for t in range(24)]),
                                   default_candidates(12), 12, 3)
        unranked = [row for row in result.tables[0].rows if row[0] == "-"]
        self.assertTrue(any("Holt-Winters" in row[1] for row in unranked))

    def test_skill_and_roughness_are_blank_when_undefined(self):
        """A perfect benchmark leaves skill blank, and a constant series has no roughness."""
        repeating = make([10 + (t % 4) for t in range(24)])
        rows = compare_smoothers(repeating, [("Naive", SeasonalNaiveSmoother(4)),
                                             ("MA(3)", MovingAverageSmoother(3))],
                                 4, 2).tables[0].rows
        self.assertIsNone(next(r for r in rows if r[1] == "MA(3)")[-1])
        flat = compare_smoothers(make([5.0] * 24), [("MA(3)", MovingAverageSmoother(3))], 4, 2)
        self.assertIsNone(flat.tables[0].rows[0][3])

    def test_random_sweep_never_crashes(self):
        """Many shapes, lengths and periods give a report or a ValueError, nothing else."""
        rng = random.Random(8)
        shapes = {
            "trend and season": lambda t: 100 + 0.8 * t + 15 * math.sin(2 * math.pi * t / 12),
            "constant": lambda t: 7.0,
            "zeros": lambda t: float(max(0, (t % 12) - 3)),
            "negative": lambda t: -50 + 0.5 * t + 10 * math.sin(2 * math.pi * t / 12),
            "noise": lambda t: rng.random() * 50,
            "all zero": lambda t: 0.0,
            "step": lambda t: 10.0 if t < 20 else 50.0,
        }
        built = 0
        for name, shape in shapes.items():
            for n in (3, 12, 24, 30, 48, 100):
                for period in (None, 2, 4, 12):
                    try:
                        full_report(make([shape(t) for t in range(n)]), period=period)
                        built += 1
                    except ValueError:
                        pass
                    except Exception as error:  # a crash is a test failure
                        self.fail(f"{name}, n={n}, period={period}: {type(error).__name__}: {error}")
        self.assertGreater(built, 50)


class CommandLineTests(unittest.TestCase):
    """Bad input gives a short message and exit code 2, not a traceback."""

    def run_main(self, *args):
        """Run the command line and return (exit code, printed text, error text)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_success_returns_zero(self):
        """The flights file produces a report and exit code 0."""
        code, out, _ = self.run_main(FLIGHTS, "--value", "passengers", "--period", "12")
        self.assertEqual(code, 0)
        self.assertIn("Key findings", out)

    def test_missing_column_and_missing_file(self):
        """A wrong column name or file name is reported as an error."""
        code, _, err = self.run_main(FLIGHTS, "--value", "nothing")
        self.assertEqual(code, 2)
        self.assertIn("not found", err)
        code, _, err = self.run_main("no_such_file.csv", "--value", "x")
        self.assertEqual(code, 2)
        self.assertIn("error", err)

    def test_series_without_a_season(self):
        """Data with no repeating cycle explains that a period must be given."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "line.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("x\n" + "\n".join(str(2 * t + 3) for t in range(60)) + "\n")
            code, _, err = self.run_main(path, "--value", "x")
        self.assertEqual(code, 2)
        self.assertIn("No seasonal period detected", err)


if __name__ == "__main__":
    unittest.main()
