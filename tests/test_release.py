"""Regression checks for data validation, model selection and exported reports."""
import tempfile
import unittest
from pathlib import Path

from trendlyzer import (TimeSeries, forecast_errors, full_report, compare_smoothers,
                        SeasonalNaiveSmoother, MovingAverageSmoother)
from trendlyzer.__main__ import main
from trendlyzer.dashboard import render_html

DATA = Path(__file__).resolve().parents[1] / "data" / "flights.csv"


class ReleaseTests(unittest.TestCase):
    """Keep forecast and presentation behavior reproducible."""

    def test_mape(self):
        """Only nonzero actuals contribute to the percentage denominator."""
        self.assertEqual(forecast_errors([0, 10], [7, 12])["mape"], 20)
        self.assertIsNone(forecast_errors([0], [2])["mape"])

    def test_invalid_pairs(self):
        """A short prediction cannot silently drop difficult observations."""
        for actual, predicted in [([], []), ([1, 2], [1]), ([1], [float("nan")])]:
            with self.assertRaises(ValueError):
                forecast_errors(actual, predicted)

    def test_hash(self):
        """Display labels have no effect on dictionary lookups."""
        self.assertEqual(len({TimeSeries([2], [1], [x]) for x in "ab"}), 1)

    def test_csv(self):
        """Accept a byte-order mark and identify truncated and malformed rows."""
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "input.csv"
            for row in ["a", "a,NaN", "a,b", "a,1,2"]:
                file.write_text("name,x\n" + row, encoding="utf-8-sig")
                with self.assertRaisesRegex(ValueError, "line 2"):
                    TimeSeries.from_csv(file, "x")
            file.write_text("x\n3", encoding="utf-8-sig")
            self.assertEqual(TimeSeries.from_csv(file, "x")[0], 3)

    def test_controls(self):
        """Reject invalid integer options before running any model."""
        for key in ["period", "holdout", "folds", "future"]:
            with self.assertRaisesRegex(ValueError, key):
                full_report(TimeSeries([2, 3], [1, 2]), **{key: -1})

    def test_partial(self):
        """A method that can only run on the latest window cannot win."""
        series = TimeSeries(range(10), range(10))
        result = compare_smoothers(series, [("short", MovingAverageSmoother(2)),
                                           ("long", SeasonalNaiveSmoother(7))], 2, 2)
        self.assertEqual([x[0] for x in result.details["ranking"]], ["short"])
        self.assertIsNone(result.details["benchmark_rmse"])

    def test_future(self):
        """Start future predictions strictly after the latest date and escape titles."""
        s = TimeSeries.from_csv(DATA, "passengers")
        report = full_report(s, 12, future=12, title="<script>test</script>")
        self.assertEqual([r[1] for r in report.tables[-1].rows], list(range(145, 157)))
        self.assertNotIn("<script>", render_html(report, s))

    def test_exports(self):
        """Infer Markdown and create a self-contained visual report."""
        with tempfile.TemporaryDirectory() as folder:
            md, html = Path(folder) / "a.md", Path(folder) / "a.html"
            self.assertEqual(main([str(DATA), "--value", "passengers", "--period", "12",
                                   "--quiet", "--html", str(html), "--out", str(md)]), 0)
            self.assertTrue(md.read_text(encoding="utf-8").startswith("# "))
            self.assertIn("<svg", html.read_text(encoding="utf-8"))
