"""Protect the time split, input dates and demonstration numbers."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from trendlyzer import (TimeSeries, ForecastStudy, full_report, RegressionTrendAnalyzer,
                        AutocorrelationAnalyzer, CycleSummaryAnalyzer, compare_smoothers)
from trendlyzer.__main__ import main
from trendlyzer.stats import linear_regression, adf_test
from trendlyzer.workflow import default_candidates
from trendlyzer.dashboard import render_html

DATA = Path(__file__).resolve().parents[1] / "data" / "flights.csv"


class StudyTests(unittest.TestCase):
    """Confirm that test data cannot choose a model."""

    @classmethod
    def setUpClass(cls):
        """Build a reference study and a monthly report."""
        cls.s = TimeSeries.from_monthly_csv(DATA, "passengers")
        cls.study = ForecastStudy(12).run(cls.s, default_candidates(12))
        cls.report = full_report(cls.s, 12, future=12, reserve=True)

    def test_selection(self):
        """Check the three validation years and the selected model."""
        self.assertEqual(self.study.value, "Holt-Winters multiplicative")
        self.assertEqual([r[1] for r in self.study.tables[2].rows],
                         ["1957-Jan", "1958-Jan", "1959-Jan"])

    def test_isolation(self):
        """Replacing the reserved year changes scores but leaves selection intact."""
        changed = TimeSeries(self.s[:-12] + (0,) * 12, self.s.index, self.s.labels)
        r = full_report(changed, 12, reserve=True)
        self.assertEqual(r.tables[14].rows, self.report.tables[14].rows)
        self.assertNotEqual(r.tables[17].rows, self.report.tables[17].rows)
        self.assertEqual([row[2] for row in r.tables[18].rows],
                         [row[2] for row in self.report.tables[18].rows])

    def test_scores(self):
        """Recompute 1960 errors using a direct arithmetic expression."""
        rows = self.study.tables[-1].rows
        self.assertEqual(len(rows), 12)
        rmse = (sum((a-b)**2 for a,b in zip(self.s[-12:], self.s[-24:-12])) / 12)**0.5
        self.assertAlmostEqual(rmse, self.study.details["baseline"]["rmse"])
        self.assertAlmostEqual(self.study.details["test"]["rmse"], 16.8816, places=3)

    def test_future(self):
        """Attach readable calendar months to projections."""
        rows = self.report.tables[-1].rows
        self.assertEqual((rows[0][-1], rows[-1][-1]), ("1961-Jan", "1961-Dec"))

    def test_html(self):
        """Display both series charts and every table."""
        html = render_html(self.report, self.s)
        self.assertEqual(html.count("<svg"), 2)
        self.assertEqual(html.count("<details"), 21)
        self.assertIn("1960-Mar", html)

    def test_reserved_period(self):
        """Require a fixed period before separating the final block."""
        with self.assertRaisesRegex(ValueError, "period"):
            full_report(self.s, reserve=True)

    def test_short_history(self):
        """Do not silently reduce the requested selection windows."""
        with self.assertRaisesRegex(ValueError, "60"):
            ForecastStudy(12).run(self.s.slice(0,59), default_candidates(12))

    def test_duplicate_method(self):
        """An ambiguous winner must be rejected."""
        with self.assertRaises(ValueError):
            compare_smoothers(self.s, default_candidates(12)[:1]*2)

    def test_calendar(self):
        """Reject skipped, reversed, duplicated and invalid months."""
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"test.csv"
            for month in ("Apr", "Jan", "Feb", "13", "bad"):
                path.write_text(f"year,month,x\n2020,Feb,2\n2020,{month},3")
                with self.assertRaises(ValueError):
                    TimeSeries.from_monthly_csv(path, "x")
            path.write_text("year,month,x\n2020,12,1\n2021,01,2")
            self.assertEqual(TimeSeries.from_monthly_csv(path, "x").labels, ("2020-Dec","2021-Jan"))

    def test_output_paths(self):
        """Protect the input file from accidental overwrite."""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stderr(io.StringIO()):
            path = Path(d)/"data.csv"
            path.write_bytes(DATA.read_bytes())
            self.assertEqual(main([str(path), "--value", "passengers", "--out", str(path)]), 2)
            self.assertEqual(path.read_bytes(), DATA.read_bytes())

    def test_constant(self):
        """A constant response gives no directional trend or slope test."""
        result = RegressionTrendAnalyzer().analyze(TimeSeries([7]*20, range(20)))
        self.assertEqual(result.value, "constant")
        self.assertIsNone(result.details["linear"]["p"])

    def test_exact_decline(self):
        """The exact-fit statistic keeps the slope sign."""
        self.assertLess(linear_regression(range(4), [4,3,2,1])["t"], 0)

    def test_bad_lengths(self):
        """Invalid lag and length arguments should have actionable errors."""
        with self.assertRaises(ValueError):
            AutocorrelationAnalyzer(max_lag=144).analyze(self.s)
        with self.assertRaises(ValueError):
            CycleSummaryAnalyzer(12).analyze(self.s.slice(0, 5))
        with self.assertRaises(ValueError):
            adf_test([1, 2, 3])
        with self.assertRaises(ValueError):
            linear_regression([1, 1], [1, 2])
