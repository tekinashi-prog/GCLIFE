"""Compose the analyzers and compare smoothers over identical dates."""
from .analyzers import (StatisticsAnalyzer, TrendAnalyzer, PatternAnalyzer,
                        StationarityAnalyzer, AnomalyAnalyzer)
from .smoothers import (MovingAverageSmoother, WeightedMovingAverageSmoother,
                        ExponentialSmoother)
from .utils import check_period
from . import visualization


class AnalysisPipeline:
    """Coordinate analysis and reporting for one series."""

    def __init__(self, series, period=12, smoothers=None):
        self.series = series
        self.period = check_period(period)
        self.analyzers = {
            "Statistics": StatisticsAnalyzer(), "Trend": TrendAnalyzer(),
            "Patterns": PatternAnalyzer(period), "Stationarity": StationarityAnalyzer(period),
            "Anomalies": AnomalyAnalyzer(period)
        }
        if smoothers is None:
            smoothers = {"Moving average (3)": MovingAverageSmoother(),
                         "Weighted moving average (3)": WeightedMovingAverageSmoother(),
                         "Exponential (0.5)": ExponentialSmoother()}
        self.smoothers = dict(smoothers)
        if not self.smoothers:
            raise ValueError("Supply at least one named smoother.")

    def run(self):
        """Analyze the original data, even if too short for smoothing."""
        return {name: analyzer.analyze(self.series)
                for name, analyzer in self.analyzers.items()}

    def summary(self):
        """Return a short text summary for the console."""
        data = self.run()
        stats = data["Statistics"]
        flags = data["Anomalies"]["Flags"]
        return (f"{len(self.series)} observations | Mean {stats['Mean']:.2f} | "
                f"Trend {data['Trend']['Trend']} | Flags {visualization.cell(flags)}")

    def _aligned(self):
        """Keep the overlapping suffix after each smoother's warm-up."""
        results = {name: method.smooth(self.series) for name, method in self.smoothers.items()}
        size = min(map(len, results.values()))
        if size < 2:
            raise ValueError("At least two shared dates are needed for comparison.")
        if any(s.index[-size:] != self.series.index[-size:] for s in results.values()):
            raise ValueError("Smoothers must preserve trailing dates.")
        return {name: s.slice(-size) for name, s in results.items()}

    def _profiles(self, aligned):
        rows = []
        for name, series in aligned.items():
            stats = self.analyzers["Statistics"].analyze(series)
            trend = self.analyzers["Trend"].analyze(series)
            flags = self.analyzers["Anomalies"].analyze(series)
            row = {key: stats[key] for key in ("Mean", "Median", "Sample SD", "Variance", "Range")}
            rows.append({"Smoother": name, **row, **trend, "Flags": flags["Flags"]})
        return rows

    def compare(self):
        """Return eight measurements per smoother over the same dates."""
        return self._profiles(self._aligned())

    def plot(self, path="trend.svg"):
        """Write an SVG line chart and return its path."""
        return visualization.save_chart(path, self.series, self._aligned())

    def report(self, folder="outputs", title="Time series analysis"):
        """Write five CSV tables and a standalone HTML report."""
        aligned = self._aligned()
        return visualization.export(folder, title, self.series, self.period,
                                    self.run(), aligned, self._profiles(aligned))
