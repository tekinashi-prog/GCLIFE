"""Check concise reporting without losing the detailed study."""
import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from trendlyzer import Report, TimeSeries, full_report
from trendlyzer.__main__ import main
from trendlyzer.dashboard import render_html

DATA = Path(__file__).resolve().parents[1] / "data" / "flights.csv"


class SummaryTests(unittest.TestCase):
    """Exercise the public API and the terminal and HTML views."""

    def test_study(self):
        """Summary and full report must describe the same reserved study."""
        data = TimeSeries.from_monthly_csv(DATA, "passengers")
        report = full_report(data, 12, reserve=True, future=12)
        text = report.summary()
        self.assertLessEqual(len(text.splitlines()), 12)
        self.assertEqual(len(report.tables), 21)
        self.assertIn("16.88 vs 50.71", text)
        self.assertIn("1961-Jan", text)
        self.assertIn("Analyzer results by smoother", report.render())

    def test_cli(self):
        """A selection-only run must never imply a separate test."""
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main([str(DATA), "--value", "passengers", "--period", "12", "--summary"])
        self.assertEqual(code, 0)
        self.assertIn("No separate final test", buffer.getvalue())
        self.assertNotIn("Next estimate", buffer.getvalue())

    def test_constant(self):
        """Describe unavailable residual scoring honestly."""
        report = full_report(TimeSeries([4] * 36, range(36)), period=4)
        self.assertIn("cannot be scored", report.summary())

    def test_escape(self):
        """User text in the overview stays plain text."""
        html = render_html(Report("Example", highlights=["<b>input</b>"]), TimeSeries([3, 4], [1, 2]))
        self.assertIn("&lt;b&gt;input&lt;/b&gt;", html)
