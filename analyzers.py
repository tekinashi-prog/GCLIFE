"""Descriptive statistics, slope and unusual observations."""
from abc import ABC, abstractmethod
from statistics import mean, median, pstdev
from .pipeline import AnalysisResult
from .timeseries import finite_number


class BaseAnalyzer(ABC):
    """Define the interface for a single analysis."""

    @abstractmethod
    def analyze(self, series):
        """Return an AnalysisResult for the input series."""


class StatisticsAnalyzer(BaseAnalyzer):
    """Calculate five descriptive statistics."""

    def analyze(self, series):
        """Report mean as the main value and four additional statistics."""
        v = series.values
        return AnalysisResult("Mean", mean(v), {"median": median(v), "min": min(v),
                              "max": max(v), "population_sd": pstdev(v)})


class TrendAnalyzer(BaseAnalyzer):
    """Classify the slope of a least-squares line."""

    def __init__(self, tolerance=0.1, relative=False):
        """Set the stable band.

        By default the band is in reading units per time unit. With
        relative=True it is a fraction of the mean reading per time unit
        (0.01 means 1% of the mean), which suits data on any scale. A series
        whose mean is zero falls back to the absolute band.
        """
        if not finite_number(tolerance) or tolerance < 0:
            raise ValueError("Tolerance must be finite and nonnegative.")
        self._tolerance = tolerance
        self._relative = bool(relative)

    @property
    def tolerance(self):
        """Return the half-width of the stable band."""
        return self._tolerance

    @property
    def relative(self):
        """Return True if the band is a fraction of the mean reading."""
        return self._relative

    def analyze(self, series):
        """Fit a line to the numeric time points and classify its slope."""
        if len(series) == 1:
            return AnalysisResult("Trend", "insufficient data", {"slope": None})
        x_mean, y_mean = mean(series.index), mean(series.values)
        numerator = sum((x-x_mean)*(y-y_mean) for x, y in zip(series.index, series.values))
        slope = numerator / sum((x-x_mean)**2 for x in series.index)
        scale = abs(y_mean) if self.relative and y_mean else 1
        change = slope / scale
        direction = "stable"
        if change > self.tolerance:
            direction = "upward"
        elif change < -self.tolerance:
            direction = "downward"
        return AnalysisResult("Trend", direction, {"slope": slope})


class AnomalyAnalyzer(BaseAnalyzer):
    """Flag unusually high or low observations using absolute z-scores."""

    def __init__(self, threshold=3):
        """Set a positive cutoff for absolute z-scores."""
        if not finite_number(threshold) or threshold <= 0:
            raise ValueError("Threshold must be finite and positive.")
        self._threshold = threshold

    @property
    def threshold(self):
        """Return the absolute z-score cutoff."""
        return self._threshold

    def analyze(self, series):
        """Return the flag count and each flagged time, reading and score.

        A population z-score cannot exceed sqrt(n - 1), so a series needs more
        than threshold**2 + 1 readings before anything can be flagged. The
        "detectable" detail is False when the series is too short.
        """
        center, spread = mean(series.values), pstdev(series.values)
        flags = []
        if spread:
            for time, reading in zip(series.index, series.values):
                score = (reading-center) / spread
                if abs(score) > self.threshold:
                    flags.append({"time": time, "reading": reading, "z": score})
        return AnalysisResult("Anomalies", len(flags), {"flags": flags,
                                                "detectable": len(series) > self.threshold ** 2 + 1})
