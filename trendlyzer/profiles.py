"""Descriptive comparisons on matched dates and exploratory long-cycle analysis."""
from .analyzers import BaseAnalyzer, TrendAnalyzer
from .decomposition import centered_moving_average
from .pipeline import AnalysisResult
from .report import Table
from .stats import acf, linear_regression
from .timeseries import TimeSeries
from .timeseries_analyzers import DescriptiveAnalyzer, ResidualAnomalyAnalyzer


class CyclicityAnalyzer(BaseAnalyzer):
    """Screen for repeated swings longer than the specified seasonal pattern."""

    def __init__(self, period):
        """Use a known seasonal period, measured in observations."""
        if type(period) is not int or period < 2:
            raise ValueError("Seasonal period must be an integer of at least 2.")
        self._period = period

    def analyze(self, series):
        """Return a candidate length in steps or None with a reason."""
        p = self._period
        smooth = [x for x in centered_moving_average(series.values, p) if x is not None]
        first, last = 2 * p, len(smooth) // 3
        lag = peak = None
        if first > last:
            status = "Insufficient history for three long cycles"
        else:
            line = linear_regression(range(len(smooth)), smooth)
            residuals = [y - (line["intercept"] + i * line["slope"])
                         for i, y in enumerate(smooth)]
            status = "No clear longer cycle"
            scale = max(map(abs, series.values))
            if max(map(abs, residuals)) > 1e-10 * scale:
                corr = acf(residuals, last + 1)
                for k in range(first, last + 1):
                    if (corr[k] >= 0.4 and corr[k-1] < corr[k] >= corr[k+1]
                            and corr[k // 2] <= -0.2):
                        lag, peak = k, corr[k]
                        status = f"Possible longer cycle of {k} steps"
                        break
        details = dict(status=status, period=p, usable=len(smooth), peak=peak,
                       min_lag=first, max_lag=last)
        table = Table("Longer cycles beyond seasonality",
                      ["Season length", "Usable points", "Cycle length", "Peak ACF", "Assessment"],
                      [[p, len(smooth), lag, peak, status]],
                      "After seasonal averaging and linear detrending, look for three repetitions "
                      "or more. The first local ACF peak at least 0.40 from twice the season length "
                      "onward must have half-lag ACF at most -0.20. Exploratory rule only.")
        return AnalysisResult("Cyclicity", lag, details, [table])


def compare_profiles(series, candidates, period, analyzers=None):
    """Apply named smoothers to the same series and compare their overlapping dates.

    Pass (name, smoother) pairs. Optional analyzers is a mapping from column
    labels to analyzers returning a scalar value. Default flags use seasonal
    residuals. Short samples and zero residual MAD leave flags undefined.
    """
    if type(period) is not int or period < 2:
        raise ValueError("Seasonal period must be an integer of at least 2.")
    outputs = {}
    shared = set(series.index)
    for name, smoother in candidates:
        if name in outputs:
            raise ValueError("Give each smoother a unique name.")
        result = smoother.smooth(series)
        outputs[name] = dict(zip(result.index, result.values))
        shared.intersection_update(result.index)
    if not outputs or len(shared) < 2:
        raise ValueError("Supply smoothers with at least two shared dates.")
    positions = [i for i, t in enumerate(series.index) if t in shared]
    times = [series.index[i] for i in positions]
    labels = [series.label(i) for i in positions]
    if analyzers is None:
        headers = ["Mean", "Median", "Sample SD", "Variance", "Range", "Slope", "Trend", "Flags"]
    else:
        if not analyzers:
            raise ValueError("Supply at least one analyzer.")
        headers = list(analyzers)
    rows = []
    for name, values in outputs.items():
        aligned = TimeSeries([values[t] for t in times], times, labels)
        if analyzers is None:
            profile = DescriptiveAnalyzer().analyze(aligned).details
            trend = TrendAnalyzer().analyze(aligned)
            flags = None
            if len(times) >= 2 * period:
                anomalies = ResidualAnomalyAnalyzer(period).analyze(aligned)
                if anomalies.details["residual_mad"]:
                    flags = anomalies.value
            cells = [profile[k] for k in ("mean", "median", "sd", "variance", "range")]
            cells.extend([trend.details["slope"], trend.value, flags])
        else:
            cells = [a.analyze(aligned).value for a in analyzers.values()]
        rows.append([name] + cells)
    note = f"Same {len(times)} dates for each smoother, {labels[0]} to {labels[-1]}."
    if analyzers is None:
        note += (" Stable means absolute slope at most 0.1 per time unit. Flags count residual "
                 "modified z-scores above 3.5 in magnitude. A dash means too little history or "
                 "zero residual MAD. Fewer flags need not mean better forecasts.")
    table = Table("Analyzer results by smoother", ["Smoother"] + headers, rows, note)
    return AnalysisResult("Smoother profiles", len(rows), {"index": times,
                          "profiles": [dict(zip(table.headers, row)) for row in rows]}, [table])
