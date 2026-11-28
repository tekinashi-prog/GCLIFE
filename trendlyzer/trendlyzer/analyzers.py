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

    def __init__(self, tolerance=0.1):
        """Set the stable band in reading units per time unit."""
        if not finite_number(tolerance) or tolerance < 0:
            raise ValueError("Tolerance must be finite and nonnegative.")
        self._tolerance = tolerance

    @property
    def tolerance(self):
        """Return the half-width of the stable band."""
        return self._tolerance

    def analyze(self, series):
        """Fit a line to the numeric time points and classify its slope."""
        if len(series) == 1:
            return AnalysisResult("Trend", "insufficient data", {"slope": None})
        x_mean, y_mean = mean(series.index), mean(series.values)
        numerator = sum((x-x_mean)*(y-y_mean) for x, y in zip(series.index, series.values))
        slope = numerator / sum((x-x_mean)**2 for x in series.index)
        direction = "stable"
        if slope > self.tolerance:
            direction = "upward"
        elif slope < -self.tolerance:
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
        """Return the flag count and each flagged time, reading and score."""
        center, spread = mean(series.values), pstdev(series.values)
        flags = []
        if spread:
            for time, reading in zip(series.index, series.values):
                score = (reading-center) / spread
                if abs(score) > self.threshold:
                    flags.append({"time": time, "reading": reading, "z": score})
        return AnalysisResult("Anomalies", len(flags), {"flags": flags})
