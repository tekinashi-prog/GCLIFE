"""Verify standalone SVGs generated for documentation and presentations."""
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree

from trendlyzer import Report, TimeSeries, full_report


class ChartTests(unittest.TestCase):
    """Check the public chart exporter using real flight observations."""

    @classmethod
    def setUpClass(cls):
        """Create the same reserved study as the demo."""
        cls.series = TimeSeries.from_monthly_csv(Path(__file__).resolve().parents[1]/"data"/"flights.csv", "passengers")
        cls.report = full_report(cls.series, period=12, reserve=True, future=12)

    def test_files(self):
        """Both SVG documents contain the expected number of plotted series."""
        with tempfile.TemporaryDirectory() as tmp:
            files = self.report.save_charts(tmp, self.series)
            self.assertEqual([len(ElementTree.parse(f).findall(".//{*}polyline")) for f in files], [2, 3])

    def test_title(self):
        """Titles containing markup and ampersands remain literal text."""
        with tempfile.TemporaryDirectory() as tmp:
            file, = Report("A & B <trial>").save_charts(tmp, self.series)
            self.assertEqual(ElementTree.parse(file).find("{*}text").text, "A & B <trial>")

    def test_months(self):
        """The chart labels distinguish observations from future periods."""
        with tempfile.TemporaryDirectory() as tmp:
            history, _ = self.report.save_charts(tmp, self.series)
            chart = Path(history).read_text(encoding="utf-8")
            for label in ["1949-Jan", "1960-Dec", "1961-Dec"]:
                self.assertIn(label, chart)
