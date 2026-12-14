"""Tests for the time-series analyzers, tabular reports and command line."""
import contextlib
import io
import os
import tempfile
import unittest
from trendlyzer import (TimeSeries, DescriptiveAnalyzer, CycleSummaryAnalyzer, RegressionTrendAnalyzer,
                        MannKendallAnalyzer, AutocorrelationAnalyzer, DecompositionAnalyzer,
                        StationarityAnalyzer, ResidualAnomalyAnalyzer, AnalysisPipeline,
                        StatisticsAnalyzer, Table, Report, MovingAverageSmoother)
from trendlyzer.__main__ import main
from trendlyzer.workflow import full_report, default_candidates
from test_stats import DATA, flights


class AnalyzerTests(unittest.TestCase):
    """Run every analyzer on the flights data and check headline numbers."""

    @classmethod
    def setUpClass(cls):
        """Load the series once."""
        cls.s = flights()

    def test_descriptive(self):
        """Profile table contains every group and matching details."""
        r = DescriptiveAnalyzer().analyze(self.s)
        self.assertAlmostEqual(r.value, 280.2986111, places=6)
        self.assertAlmostEqual(r.details["cv_pct"], 42.7995, places=3)
        self.assertEqual({row[0] for row in r.tables[0].rows} - {""},
                         {"Central tendency", "Dispersion", "Shape", "Position", "Size"})
        with self.assertRaises(ValueError):
            DescriptiveAnalyzer().analyze(TimeSeries([1], [1]))
        with self.assertRaises(ValueError):
            DescriptiveAnalyzer(trim=0.6)

    def test_cycle_summary(self):
        """Twelve yearly cycles, twelve months, growth near 12.8%."""
        r = CycleSummaryAnalyzer(12, ["J", "F", "M", "A", "M2", "J2", "J3", "A2", "S", "O", "N", "D"]).analyze(self.s)
        by_cycle, by_season = r.tables
        self.assertEqual((r.value, len(by_cycle.rows), len(by_season.rows)), (12, 12, 12))
        self.assertEqual(by_cycle.rows[0][3], 1520 / 12)
        self.assertEqual(by_cycle.rows[0][8], 1520)
        self.assertAlmostEqual(r.details["cagr_pct"], 12.79, places=1)
        self.assertAlmostEqual(by_season.rows[6][8], 125.34, places=1)
        partial = CycleSummaryAnalyzer(12).analyze(self.s.slice(0, 30))
        self.assertEqual(partial.tables[0].rows[-1][2], 6)
        with self.assertRaises(ValueError):
            CycleSummaryAnalyzer(12, ["only one"]).analyze(self.s)

    def test_regression_trend(self):
        """Both models are significant and log-linear fits better."""
        r = RegressionTrendAnalyzer(period=12).analyze(self.s)
        self.assertEqual(r.value, "upward")
        self.assertGreater(r.details["log_linear"]["r2"], r.details["linear"]["r2"])
        self.assertAlmostEqual(r.details["growth_pct"], 1.0101, places=3)
        flat = RegressionTrendAnalyzer().analyze(TimeSeries([5, 6, 5, 6, 5, 6, 5, 6], range(8)))
        self.assertEqual(flat.value, "no significant trend")
        self.assertEqual(RegressionTrendAnalyzer().analyze(TimeSeries([1, 2], [1, 2])).value, "insufficient data")

    def test_mann_kendall_analyzer(self):
        """Plain and seasonal tests are reported."""
        r = MannKendallAnalyzer(12).analyze(self.s)
        self.assertEqual((r.value, len(r.tables[0].rows)), ("increasing", 2))

    def test_autocorrelation_analyzer(self):
        """Detects period 12 and rejects white noise."""
        r = AutocorrelationAnalyzer(period=12).analyze(self.s)
        self.assertEqual(r.value, 12)
        self.assertEqual(len(r.tables[0].rows), 24)
        self.assertLess(r.details["ljung_box"][1], 1e-6)

    def test_decomposition_analyzer(self):
        """Auto mode picks multiplicative for growing seasonal swings."""
        r = DecompositionAnalyzer(12).analyze(self.s)
        self.assertEqual(r.value, "multiplicative")
        self.assertAlmostEqual(r.details["seasonal_strength"], 0.9337, places=3)
        self.assertEqual(DecompositionAnalyzer(12, "additive").analyze(self.s).value, "additive")
        with self.assertRaises(ValueError):
            DecompositionAnalyzer(model="bad")

    def test_stationarity_analyzer(self):
        """Level is non-stationary and seasonal differencing resolves it."""
        r = StationarityAnalyzer(12).analyze(self.s)
        self.assertEqual(r.value, "non-stationary")
        self.assertEqual(len(r.tables[0].rows), 4)
        self.assertIn("Seasonal difference", r.tables[0].note)

    def test_residual_anomalies(self):
        """A planted spike on top of trend and season is found."""
        values = list(self.s.values)
        values[100] *= 1.6
        r = ResidualAnomalyAnalyzer(12).analyze(TimeSeries(values, self.s.index, self.s.labels))
        times = [f["time"] for f in r.details["flags"]]
        self.assertIn(self.s.label(100), times)
        clean = ResidualAnomalyAnalyzer(12, threshold=10).analyze(self.s)
        self.assertEqual(clean.value, 0)
        self.assertEqual(clean.tables[0].rows, [])

    def test_period_detection_fallback(self):
        """Without a period, analyzers detect one; undetectable data raises."""
        self.assertEqual(CycleSummaryAnalyzer().analyze(self.s).details["period"], 12)
        with self.assertRaises(ValueError):
            CycleSummaryAnalyzer().analyze(TimeSeries(range(1, 8), range(7)))

    def test_pipeline_report_with_old_and_new_analyzers(self):
        """The pipeline renders tables for new and original analyzers alike."""
        p = AnalysisPipeline(self.s, [StatisticsAnalyzer(), RegressionTrendAnalyzer()], MovingAverageSmoother(3))
        text = p.report().render()
        for expected in ("Mean", "Trend regression", "Smoothed series: MA(3)", "1960-Dec"):
            self.assertIn(expected, text)


class ReportTests(unittest.TestCase):
    """Table rendering, exports and the command line."""

    def test_table_formats(self):
        """Grid and Markdown output align numbers and handle empty tables."""
        t = Table("Demo", ["Name", "Value"], [["a", 1.5], ["bb", 1234.5678], ["c", None]], "hello")
        grid = t.to_text()
        self.assertIn("|   1.5000 |", grid)
        self.assertIn("1,234.57", grid)
        self.assertTrue(grid.startswith("+"))
        md = t.to_text("markdown")
        self.assertIn("---:", md)
        self.assertIn("(none)", Table("E", ["x"], []).to_text())
        self.assertEqual(t.to_csv().splitlines()[0], "Name,Value")

    def test_report_save(self):
        """Reports save as text, Markdown and a folder of CSV tables."""
        rep = Report("Demo", ["meta"], [Table("First table", ["a"], [[1]], "note")])
        with tempfile.TemporaryDirectory() as d:
            rep.save(os.path.join(d, "r.md"))
            rep.save(os.path.join(d, "r.txt"))
            for name, start in (("r.md", "# Demo"), ("r.txt", "=")):
                with open(os.path.join(d, name), encoding="utf-8") as handle:
                    self.assertTrue(handle.read().startswith(start))
            paths = rep.save_csv(os.path.join(d, "csv"))
            self.assertEqual(os.path.basename(paths[0]), "01_first_table.csv")

    def test_full_report_and_cli(self):
        """The one-call report and the CLI both work on the flights CSV."""
        report = full_report(flights(), period=12, folds=2)
        titles = [t.title for t in report.tables]
        self.assertEqual(titles[0], "Key findings")
        for needed in ("Descriptive statistics", "Trend regression", "Mann-Kendall trend test",
                       "Autocorrelation function", "Decomposition summary", "Stationarity (ADF unit-root test)"):
            self.assertIn(needed, titles)
        self.assertTrue(any(t.startswith("Smoother experiment") for t in titles))
        with tempfile.TemporaryDirectory() as d:
            out, csv_dir = os.path.join(d, "report.md"), os.path.join(d, "tables")
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                main([DATA, "--value", "passengers", "--labels", "year", "month", "--folds", "2",
                      "--style", "markdown", "--out", out, "--csv-dir", csv_dir])
            self.assertIn("Key findings", buffer.getvalue())
            self.assertTrue(os.path.getsize(out) > 1000)
            self.assertGreater(len(os.listdir(csv_dir)), 10)

    def test_candidates_without_multiplicative_for_nonpositive_data(self):
        """Nonpositive data drops multiplicative candidates."""
        names = [n for n, _ in default_candidates(12, positive=False)]
        self.assertFalse(any("multiplicative" in n or "HW-mult" in n for n in names))


if __name__ == "__main__":
    unittest.main()
