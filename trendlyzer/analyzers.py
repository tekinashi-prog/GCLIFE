"""Five analyses with a common analyze(series) interface."""
from abc import ABC, abstractmethod
from . import stats
from .utils import finite_number, check_period


class BaseAnalyzer(ABC):
    """Base interface for interchangeable analyzers."""

    @abstractmethod
    def analyze(self, series):
        """Return named results for one series."""


class StatisticsAnalyzer(BaseAnalyzer):
    """Use sample dispersion and population moments for shape."""

    def analyze(self, series):
        v = series.values
        return {"Count": len(v), "Mean": stats.mean(v), "Median": stats.median(v),
                "Sample SD": stats.stdev(v, 1) if len(v) > 1 else None,
                "Variance": stats.variance(v, 1) if len(v) > 1 else None,
                "Min": min(v), "Max": max(v), "Range": max(v)-min(v),
                "Skewness": stats.skewness(v), "Excess kurtosis": stats.kurtosis(v)}


def _slope(x, y):
    """Least squares slope of y on x."""
    a, b = stats.mean(x), stats.mean(y)
    return sum((i-a)*(j-b) for i, j in zip(x, y)) / sum((i-a)**2 for i in x)


class TrendAnalyzer(BaseAnalyzer):
    """Classify slopes within an absolute tolerance as stable."""

    def __init__(self, tolerance=0.1):
        if not finite_number(tolerance) or tolerance < 0:
            raise ValueError("Tolerance must be finite and nonnegative.")
        self._tolerance = tolerance

    def analyze(self, series):
        if len(series) < 2:
            return {"Slope": None, "Trend": "Insufficient data"}
        slope = _slope(series.index, series.values)
        direction = "stable"
        if abs(slope) > self._tolerance:
            direction = "upward" if slope > 0 else "downward"
        return {"Slope": slope, "Trend": direction}


def _cycle(trend, period):
    """Look for a repeated long swing in the detrended moving average."""
    y = [x for x in trend if x is not None]
    last = len(y)//3
    if last < 2*period:
        return "Insufficient history"
    slope = _slope(range(len(y)), y)
    residuals = [v - i*slope for i, v in enumerate(y)]
    if stats.stdev(residuals) <= 1e-10 * max(map(abs, y)):
        return "No clear longer cycle"
    r = stats.acf(residuals, last+1)
    for k in range(2*period, last+1):
        if r[k] >= 0.4 and r[k-1] < r[k] >= r[k+1] and r[k//2] <= -0.2:
            return f"Possible cycle of {k} steps"
    return "No clear longer cycle"


class PatternAnalyzer(BaseAnalyzer):
    """Measure seasonal strength and screen for longer cycles."""

    def __init__(self, period=12):
        self._period = check_period(period)

    def analyze(self, series):
        if len(series) < 2*self._period:
            return {"Seasonal strength": None, "Longer cycles": "Insufficient history"}
        d = stats.components(series.values, self._period)
        return {"Seasonal strength": stats.seasonal_strength(d),
                "Decomposition": d["model"], "Longer cycles": _cycle(d["trend"], self._period)}


class StationarityAnalyzer(BaseAnalyzer):
    """Compare the level, first differences and seasonal differences."""

    def __init__(self, period=12):
        self._period = check_period(period)

    def analyze(self, series):
        seasonal = stats.diff(series, self._period)
        variants = {"Original": series.values, "First difference": stats.diff(series),
                    f"Seasonal difference ({self._period})": seasonal,
                    "Seasonal then first": stats.diff(seasonal)}
        results = {}
        for name, data in variants.items():
            try:
                if len(data) < 20 or not stats.stdev(data):
                    raise ValueError("Insufficient variation or history.")
                test = stats.adf_test(data)
                verdict = "Reject unit root" if test["stationary"] else "Fail to reject"
                results[name] = (len(data), test["lag"], test["stat"], verdict)
            except ValueError:
                results[name] = (len(data), None, None, "Unavailable")
        return results


class AnomalyAnalyzer(BaseAnalyzer):
    """Score seasonal residuals using the median absolute deviation."""

    def __init__(self, period=12, threshold=3.5):
        self._period = check_period(period)
        if not finite_number(threshold) or threshold <= 0:
            raise ValueError("Threshold must be positive and finite.")
        self._threshold = threshold

    def analyze(self, series):
        if len(series) < 2*self._period:
            return {"Flags": None, "Points": [], "Reason": "Need two full periods"}
        d = stats.components(series.values, self._period)
        residuals = [v for v in d["resid"] if v is not None]
        center, spread = stats.median(residuals), stats.mad(residuals)
        if not spread:
            return {"Flags": None, "Points": [], "Reason": "Zero residual MAD"}
        points = []
        for i, value in enumerate(d["resid"]):
            if value is not None:
                score = 0.6745 * (value-center) / spread
                if abs(score) > self._threshold:
                    points.append((series.label(i), series[i], score))
        return {"Flags": len(points), "Points": points, "Reason": ""}
