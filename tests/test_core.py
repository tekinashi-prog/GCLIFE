"""Public behavior, failure cases and the v0.5.1 comparison benchmark."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree
import trendlyzer as t
from trendlyzer import stats

DATA = Path(__file__).resolve().parents[1] / "data/flights.csv"


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.s = t.TimeSeries([1, 2, 3, 4], labels="abcd")
        self.flights = t.TimeSeries.from_monthly_csv(DATA, "passengers")
        self.pipeline = t.AnalysisPipeline(self.flights)

    def test_abstract(self):
        for base in (t.BaseAnalyzer, t.BaseSmoother):
            with self.assertRaises(TypeError):
                base()

    def test_simple(self):
        result = t.MovingAverageSmoother().smooth(self.s)
        self.assertEqual(result.values, (2, 3))
        self.assertEqual(result.labels, ("c", "d"))
        self.assertEqual(result.index, (3, 4))

    def test_weighted(self):
        result = t.WeightedMovingAverageSmoother().smooth(self.s)
        self.assertAlmostEqual(result[0], 14/6)
        self.assertAlmostEqual(result[1], 20/6)

    def test_exponential(self):
        self.assertEqual(t.ExponentialSmoother().smooth(self.s).values, (1, 1.5, 2.25, 3.125))
        self.assertEqual(t.ExponentialSmoother(1).smooth(self.s), self.s)

    def test_settings(self):
        for value in (True, 0, -1, 2.5, None):
            with self.assertRaises(ValueError):
                t.MovingAverageSmoother(value)
            with self.assertRaises(ValueError):
                t.AnalysisPipeline(self.s, value)
            with self.assertRaises(ValueError):
                t.ExponentialSmoother(value)

    def test_oversize(self):
        with self.assertRaises(ValueError):
            t.MovingAverageSmoother(5).smooth(self.s)

    def test_monthly_validation(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "data.csv"
            for month in ("Jan", "Mar", "13", "unknown"):
                path.write_text(f"year,month,y\n2001,Jan,2\n2001,{month},5\n")
                with self.assertRaises(ValueError):
                    t.TimeSeries.from_monthly_csv(path, "y")

    def test_bad_csv(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "data.csv"
            for data in ("y,y\n2,4", "y\nNaN", "y\ninf", "y,x\n2", "y\n2,3"):
                path.write_text(data)
                with self.assertRaises(ValueError):
                    t.TimeSeries.from_csv(path, "y")

    def test_short(self):
        pipe = t.AnalysisPipeline(t.TimeSeries([1]))
        self.assertIsNone(pipe.run()["Statistics"]["Sample SD"])
        self.assertIsNone(pipe.run()["Trend"]["Slope"])
        self.assertIsNone(pipe.run()["Anomalies"]["Flags"])
        with self.assertRaises(ValueError):
            pipe.compare()

    def test_constant(self):
        result = t.AnalysisPipeline(t.TimeSeries([42]*100)).run()
        self.assertEqual(result["Trend"]["Trend"], "stable")
        self.assertIsNone(result["Statistics"]["Skewness"])
        self.assertEqual(result["Anomalies"]["Reason"], "Zero residual MAD")
        self.assertEqual(result["Stationarity"]["Original"][-1], "Unavailable")

    def test_stats(self):
        row = t.StatisticsAnalyzer().analyze(self.s)
        self.assertEqual(row["Mean"], 2.5)
        self.assertEqual(row["Median"], 2.5)
        self.assertAlmostEqual(row["Variance"], 5/3)
        self.assertAlmostEqual(row["Excess kurtosis"], -1.36)
        self.assertEqual(row["Skewness"], 0)
        self.assertEqual(stats.diff(self.s, 2), [2, 2])

    def test_trend_units(self):
        series = t.TimeSeries([9, 6, 3], [2, 4, 6])
        self.assertEqual(t.TrendAnalyzer().analyze(series), {"Trend": "downward", "Slope": -1.5})
        self.assertEqual(t.TrendAnalyzer(2).analyze(series)["Trend"], "stable")

    def test_patterns(self):
        result = t.PatternAnalyzer(4).analyze(t.TimeSeries([-2, 0, 2, 0]*10))
        self.assertAlmostEqual(result["Seasonal strength"], 1)
        self.assertEqual(result["Decomposition"], "additive")

    def test_long_cycle(self):
        from math import sin, pi
        s = t.TimeSeries([sin(2*pi*i/16) for i in range(160)])
        self.assertIn("16 steps", t.PatternAnalyzer(4).analyze(s)["Longer cycles"])

    def test_flights(self):
        result = self.pipeline.run()
        self.assertAlmostEqual(result["Patterns"]["Seasonal strength"], 0.93366069)
        self.assertEqual([p[0] for p in result["Anomalies"]["Points"]],
                         ["1951-Mar", "1952-Feb", "1953-Apr", "1960-Mar"])
        for row, target in zip(result["Stationarity"].values(), [0.815369, -2.829267, -3.383021, -15.595618]):
            self.assertAlmostEqual(row[2], target, places=5)

    def test_comparison(self):
        rows = self.pipeline.compare()
        self.assertEqual(len(rows), 3)
        targets = [(280.5, 261.666667, 116.940083, 13674.983058, 475.333333, 2.679505, 0),
                   (281.194836, 263, 117.190302, 13733.566971, 486, 2.676037, 1),
                   (280.343267, 262.815328, 115.497841, 13339.751329, 465.929907, 2.672510, 0)]
        for row, expected in zip(rows, targets):
            self.assertEqual(row["Trend"], "upward")
            for key, value in zip(["Mean", "Median", "Sample SD", "Variance", "Range", "Slope", "Flags"], expected):
                self.assertAlmostEqual(row[key], value, places=5)

    def test_custom_windows(self):
        pipe = t.AnalysisPipeline(self.s, smoothers={"A": t.MovingAverageSmoother(2),
                                                     "B": t.ExponentialSmoother(1)})
        self.assertEqual([row["Mean"] for row in pipe.compare()], [2.5, 3])

    def test_exports(self):
        with TemporaryDirectory() as folder:
            path = self.pipeline.report(folder, "A < B")
            html = path.read_text(encoding="utf-8")
            self.assertIn("A &lt; B", html)
            self.assertIn("142 shared dates", html)
            self.assertEqual(html.count("<table>"), 5)
            self.assertEqual(len(list(Path(folder).glob("*.csv"))), 5)
            with (Path(folder)/"05_comparison.csv").open() as file:
                self.assertEqual(len(list(csv.reader(file))), 4)
            svg = ElementTree.parse(self.pipeline.plot(Path(folder)/"chart.svg"))
            self.assertEqual(len(svg.findall(".//{*}polyline")), 6)
