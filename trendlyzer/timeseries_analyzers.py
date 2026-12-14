"""Time-series analyzers: descriptive profile, cycles, trend tests, autocorrelation,
decomposition, stationarity and residual-based anomaly detection.

Each analyzer returns an AnalysisResult with a headline value, a details dict for
programs and one or more report tables for people.
"""
from math import sqrt
from . import stats
from .analyzers import BaseAnalyzer
from .decomposition import choose_model, decompose, strengths
from .pipeline import AnalysisResult
from .report import Table, format_p


def _period(series, period, needed=True):
    """Return the given seasonal period or detect it from the data."""
    if period is not None:
        if type(period) is not int or period < 2:
            raise ValueError("Period must be an integer of at least 2.")
        return period
    found = stats.detect_period(series.values)
    if found is None and needed:
        raise ValueError("No seasonal period detected; pass period=.")
    return found


def _names(period, season_names):
    """Season names, defaulting to 1..period."""
    if season_names is None:
        return [str(k + 1) for k in range(period)]
    if len(season_names) != period:
        raise ValueError("Supply one season name per period position.")
    return list(season_names)


class DescriptiveAnalyzer(BaseAnalyzer):
    """Central tendency, dispersion, shape and position in one profile."""

    def __init__(self, trim=0.1):
        """Choose the share trimmed from each tail for the trimmed mean."""
        if not 0 <= trim < 0.5:
            raise ValueError("Trim must be in [0, 0.5).")
        self._trim = trim

    def analyze(self, series):
        """Return the mean as value and a grouped statistics table."""
        v = series.values
        if len(v) < 2:
            raise ValueError("Descriptive profile needs at least two readings.")
        s = sorted(v)
        mo, kind = stats.mode(v)
        q1, q3 = stats.quantile(s, .25, True), stats.quantile(s, .75, True)
        m, sd = stats.mean(v), stats.stdev(v, 1)
        d = {"n": len(v), "mean": m, "median": stats.median(v), "mode": mo, "mode_kind": kind,
             "trimmed_mean": stats.trimmed_mean(v, self._trim), "geometric_mean": stats.geometric_mean(v),
             "harmonic_mean": stats.harmonic_mean(v), "sd": sd, "variance": stats.variance(v, 1),
             "range": s[-1] - s[0], "iqr": q3 - q1, "mad": stats.mad(v), "cv_pct": 100 * sd / m if m else None,
             "skewness": stats.skewness(v), "kurtosis": stats.kurtosis(v), "min": s[0], "q1": q1,
             "q3": q3, "max": s[-1], "p5": stats.quantile(s, .05, True), "p95": stats.quantile(s, .95, True)}
        rows = [["Central tendency", "Mean", d["mean"]], ["", "Median", d["median"]],
                ["", f"Mode ({kind})", d["mode"]],
                ["", f"Trimmed mean ({self._trim:.0%} each tail)", d["trimmed_mean"]],
                ["", "Geometric mean", d["geometric_mean"]], ["", "Harmonic mean", d["harmonic_mean"]],
                ["Dispersion", "Std deviation (sample)", sd], ["", "Variance (sample)", d["variance"]],
                ["", "Range", d["range"]], ["", "Interquartile range", d["iqr"]],
                ["", "Median abs. deviation", d["mad"]], ["", "Coefficient of variation %", d["cv_pct"]],
                ["Shape", "Skewness", d["skewness"]], ["", "Excess kurtosis", d["kurtosis"]],
                ["Position", "Minimum", d["min"]], ["", "5th percentile", d["p5"]],
                ["", "1st quartile", q1], ["", "3rd quartile", q3], ["", "95th percentile", d["p95"]],
                ["", "Maximum", d["max"]], ["Size", "Observations", d["n"]]]
        tilt = "right-skewed (mean above median)" if d["skewness"] > 0.5 else \
            "left-skewed (mean below median)" if d["skewness"] < -0.5 else "roughly symmetric"
        note = (f"Distribution is {tilt}; excess kurtosis {d['kurtosis']:+.2f} means "
                f"{'heavier' if d['kurtosis'] > 0.5 else 'lighter' if d['kurtosis'] < -0.5 else 'near-normal'} tails. "
                "These describe the level distribution and ignore time order.")
        return AnalysisResult("Descriptive profile", m, d,
                              [Table("Descriptive statistics", ["Group", "Statistic", "Value"], rows, note)])


class CycleSummaryAnalyzer(BaseAnalyzer):
    """Summarise each full cycle (e.g. each year) and each position in the cycle."""

    def __init__(self, period=None, season_names=None):
        """Give the season length (detected from the data when omitted)."""
        self._period, self._names = period, season_names

    def analyze(self, series):
        """Return the number of cycles and two tables: by cycle and by season."""
        m = _period(series, self._period)
        names, v, n = _names(m, self._names), series.values, len(series)
        if n < m:
            raise ValueError("A cycle summary needs at least one full cycle.")
        cycles = [list(range(i, min(i + m, n))) for i in range(0, n, m)]
        rows, prev, full_means = [], None, []
        for c, idx in enumerate(cycles, 1):
            x = [v[i] for i in idx]
            mu = stats.mean(x)
            if len(idx) == m:
                full_means.append(mu)
            rows.append([c, series.label(idx[0]), len(x), mu, stats.median(x),
                         stats.stdev(x, 1) if len(x) > 1 else None, min(x), max(x), sum(x),
                         None if not prev else 100 * (mu / prev - 1)])
            prev = mu
        by_cycle = Table("Summary by cycle", ["Cycle", "Starts", "n", "Mean", "Median", "Std dev",
                                              "Min", "Max", "Total", "Mean change %"], rows)
        overall = stats.mean(v)
        srows = []
        for k in range(m):
            x = v[k::m]
            mu = stats.mean(x)
            srows.append([names[k], len(x), mu, stats.median(x), stats.stdev(x, 1) if len(x) > 1 else None,
                          min(x), max(x), 100 * stats.stdev(x, 1) / mu if len(x) > 1 and mu else None,
                          100 * mu / overall if overall else None])
        by_season = Table("Summary by season position",
                          ["Season", "n", "Mean", "Median", "Std dev", "Min", "Max", "CV %", "Index (overall=100)"],
                          srows)
        details = {"cycles": len(cycles), "period": m}
        if len(full_means) > 1 and full_means[0] > 0 and full_means[-1] > 0:
            cagr = 100 * ((full_means[-1] / full_means[0]) ** (1 / (len(full_means) - 1)) - 1)
            details["cagr_pct"] = cagr
            by_cycle.note = (f"Compound growth of cycle means across {len(full_means)} full cycles: "
                             f"{cagr:.2f}% per cycle.")
        peak = max(range(m), key=lambda k: srows[k][2])
        low = min(range(m), key=lambda k: srows[k][2])
        by_season.note = f"Highest average season: {names[peak]}; lowest: {names[low]}."
        return AnalysisResult("Cycle summary", len(cycles), details, [by_cycle, by_season])


class RegressionTrendAnalyzer(BaseAnalyzer):
    """Fit linear and log-linear (constant growth rate) trends with inference."""

    def __init__(self, alpha=0.05, period=None):
        """Set the significance level; period expresses growth per cycle."""
        if not 0 < alpha < 1:
            raise ValueError("Alpha must be in (0, 1).")
        self._alpha, self._period = alpha, period

    def analyze(self, series):
        """Return 'upward', 'downward' or 'no significant trend' plus a model table."""
        if len(series) < 4:
            return AnalysisResult("Regression trend", "insufficient data", {})
        x, y = list(series.index), list(series.values)
        lin = stats.linear_regression(x, y)
        rows = [["Linear", lin["slope"], lin["se"], lin["t"], format_p(lin["p"]), lin["r2"],
                 f"[{lin['ci'][0]:.4f}, {lin['ci'][1]:.4f}]" if lin["ci"] else None,
                 f"{lin['slope']:+.4f} per time unit"]]
        details = {"linear": lin, "alpha": self._alpha}
        if min(y) > 0:
            from math import exp, log
            lg = stats.linear_regression(x, [log(a) for a in y])
            growth = 100 * (exp(lg["slope"]) - 1)
            text = f"{growth:+.3f}% per time unit"
            if self._period:
                text += f" ({100 * (exp(lg['slope'] * self._period * series.step) - 1):+.2f}% per cycle)"
            rows.append(["Log-linear", lg["slope"], lg["se"], lg["t"], format_p(lg["p"]), lg["r2"],
                         f"[{lg['ci'][0]:.4f}, {lg['ci'][1]:.4f}]" if lg["ci"] else None, text])
            details.update(log_linear=lg, growth_pct=growth)
        direction = ("constant" if lin["p"] is None else "no significant trend" if lin["p"] >= self._alpha
                     else "upward" if lin["slope"] > 0 else "downward")
        note = (f"Slope p-value tests H0: slope = 0 at alpha = {self._alpha}. Log-linear slope is the "
                f"continuous growth rate. R2 values on different response scales cannot be compared directly. Serial correlation can distort ordinary slope tests. Trend: {direction}.")
        return AnalysisResult("Regression trend", direction, details, [Table(
            "Trend regression", ["Model", "Slope", "Std error", "t", "p-value", "R2", "95% CI (slope)",
                                 "Interpretation"], rows, note)])


class MannKendallAnalyzer(BaseAnalyzer):
    """Distribution-free Mann-Kendall trend test with Sen's slope."""

    def __init__(self, period=None, alpha=0.05):
        """Add the seasonal variant when a period is given."""
        self._period, self._alpha = period, alpha

    def analyze(self, series):
        """Return the verdict of the seasonal test (or the plain test without a period)."""
        if len(series) < 4:
            return AnalysisResult("Mann-Kendall", "insufficient data", {})
        v, t = list(series.values), list(series.index)
        plain = stats.mann_kendall(v, t, None, self._alpha)
        results = [("Mann-Kendall", plain)]
        if self._period:
            results.append((f"Seasonal MK (period {self._period})",
                            stats.mann_kendall(v, t, self._period, self._alpha)))
        rows = [[name, r["S"], r["z"], format_p(r["p"]), r["tau"], r["sen_slope"], r["verdict"]]
                for name, r in results]
        final = results[-1][1]
        return AnalysisResult("Mann-Kendall", final["verdict"], {"tests": dict(results)}, [Table(
            "Mann-Kendall trend test", ["Test", "S", "Z", "p-value", "Kendall tau", "Sen slope / time unit",
                                        "Verdict"], rows,
            "Non-parametric: needs no normality. The seasonal version ranks values within each season so "
            "repeating seasonal swings cannot be mistaken for a trend. Sen slope = median pairwise slope.")])


class AutocorrelationAnalyzer(BaseAnalyzer):
    """ACF, PACF, Ljung-Box test and seasonal period detection."""

    def __init__(self, max_lag=None, period=None):
        """Set the number of lags (default 2 seasons, or 20) and an optional known period."""
        self._max_lag, self._period = max_lag, period

    def analyze(self, series):
        """Return the detected seasonal period (or None) with ACF/PACF and test tables."""
        n = len(series)
        detected = stats.detect_period(series.values) if n >= 12 else None
        period = self._period or detected
        if self._max_lag is not None and (type(self._max_lag) is not int or not 1 <= self._max_lag < n):
            raise ValueError("max_lag must be positive and smaller than the series.")
        lags = self._max_lag or min(2 * period if period else 20, n // 2 - 1)
        if lags < 1:
            raise ValueError("Series too short for autocorrelation.")
        rho = stats.acf(series.values, lags)
        partial = stats.pacf(rho)
        band = 1.96 / sqrt(n)
        rows = [[k, rho[k], partial[k], band, abs(rho[k]) > band, abs(partial[k]) > band]
                for k in range(1, lags + 1)]
        q, p = stats.ljung_box(rho, n, lags)
        diag = [["Ljung-Box Q", q], [f"Ljung-Box p (lags 1-{lags})", format_p(p)],
                ["Autocorrelated?", "yes (H0 of white noise rejected)" if p < 0.05 else "no"],
                ["Lag-1 autocorrelation", rho[1]], ["Seasonal period (from ACF peak of differences)", detected],
                ["Significance band (+/-)", band]]
        details = {"acf": rho, "pacf": partial, "ljung_box": (q, p), "period": detected, "band": band}
        return AnalysisResult("Autocorrelation", detected, details, [
            Table("Autocorrelation function", ["Lag", "ACF", "PACF", "95% band", "ACF signif.", "PACF signif."],
                  rows, "Slowly decaying ACF suggests a trend; peaks at multiples of the period suggest seasonality."),
            Table("Autocorrelation diagnostics", ["Measure", "Value"], diag)])


class DecompositionAnalyzer(BaseAnalyzer):
    """Classical trend / seasonal / residual decomposition with strength measures."""

    def __init__(self, period=None, model="auto", season_names=None):
        """Choose additive, multiplicative or 'auto' (picks the lower relative noise)."""
        if model not in ("auto", "additive", "multiplicative"):
            raise ValueError("Model must be 'auto', 'additive' or 'multiplicative'.")
        self._period, self._model, self._names = period, model, season_names

    def analyze(self, series):
        """Return the chosen model name with summary and seasonal-index tables."""
        m = _period(series, self._period)
        model = choose_model(series.values, m) if self._model == "auto" else self._model
        dec = decompose(series.values, m, model)
        ft, fs = strengths(dec)
        res = [r for r in dec["resid"] if r is not None]
        names, idx = _names(m, self._names), dec["indices"]
        mult = model == "multiplicative"
        peak, low = max(range(m), key=idx.__getitem__), min(range(m), key=idx.__getitem__)
        summary = [["Model", model + (" (auto-selected)" if self._model == "auto" else "")],
                   ["Seasonal period", m], ["Trend strength (0-1)", ft], ["Seasonal strength (0-1)", fs],
                   ["Residual std dev" + (" (ratio)" if mult else ""), stats.stdev(res, 1)],
                   ["Peak season", f"{names[peak]} ({'x' + format(idx[peak], '.4f') if mult else format(idx[peak], '+.2f')})"],
                   ["Trough season", f"{names[low]} ({'x' + format(idx[low], '.4f') if mult else format(idx[low], '+.2f')})"]]
        rows = [[names[k], idx[k], (idx[k] - 1) * 100 if mult else None] for k in range(m)]
        heads = ["Season", "Seasonal index", "Effect vs trend %"] if mult else ["Season", "Seasonal effect", "-"]
        if not mult:
            rows = [[r[0], r[1]] for r in rows]
            heads = heads[:2]
        details = {"model": model, "trend_strength": ft, "seasonal_strength": fs, "components": dec}
        return AnalysisResult("Decomposition", model, details, [
            Table("Decomposition summary", ["Measure", "Value"], summary,
                  "Strength = 1 - Var(residual) / Var(component + residual) (Hyndman); values near 1 mean a "
                  "dominant component."),
            Table("Seasonal indices", heads, rows)])


class StationarityAnalyzer(BaseAnalyzer):
    """Augmented Dickey-Fuller tests on the level and on differenced versions."""

    def __init__(self, period=None, regression="c"):
        """Choose 'c' (constant) or 'ct' (constant + trend) and an optional seasonal period."""
        if regression not in ("c", "ct"):
            raise ValueError("Regression must be 'c' or 'ct'.")
        self._period, self._reg = period, regression

    def analyze(self, series):
        """Return 'stationary' or 'non-stationary' for the level, plus a test table."""
        v = list(series.values)
        m = self._period or stats.detect_period(v)
        variants = [("Level", v), ("1st difference", stats.diff(v))]
        if m and len(v) > 3 * m:
            seasonal = stats.diff(v, m)
            variants += [(f"Seasonal difference (lag {m})", seasonal),
                         (f"Seasonal + 1st difference", stats.diff(seasonal))]
        rows, details, advice = [], {}, None
        for name, data in variants:
            try:
                r = stats.adf_test(data, regression=self._reg)
            except ValueError:
                continue
            details[name] = r
            rows.append([name, len(data), r["lag"], r["stat"], r["crit_1"], r["crit_5"], r["crit_10"],
                         "reject unit root" if r["stationary"] else "fail to reject"])
            if advice is None and r["stationary"]:
                advice = name
        verdict = "stationary" if details.get("Level", {}).get("stationary") else "non-stationary"
        if "Level" not in details:
            verdict = "unavailable"
        note = ("H0: unit root (non-stationary). Reject H0 when the statistic is below the critical value. "
                "Lags chosen by AIC; critical values are asymptotic MacKinnon values. "
                + (f"First transformation rejecting a unit root: {advice}." if advice and advice != "Level"
                   else "" if advice else "No available test rejected a unit root at 5%."))
        return AnalysisResult("Stationarity", verdict, details, [Table(
            "Stationarity (ADF unit-root test)", ["Series", "n", "Lags", "ADF stat", "1% crit", "5% crit",
                                                   "10% crit", "Result @5%"], rows, note)])


class ResidualAnomalyAnalyzer(BaseAnalyzer):
    """Flag points that deviate from trend + seasonality using a robust z-score."""

    def __init__(self, period=None, threshold=3.5, model="auto"):
        """Set the modified z-score cutoff (3.5 is the usual Iglewicz-Hoaglin value)."""
        if threshold <= 0:
            raise ValueError("Threshold must be positive.")
        self._period, self._threshold, self._model = period, threshold, model

    def analyze(self, series):
        """Return the number of flagged points and a table of them."""
        m = _period(series, self._period)
        model = choose_model(series.values, m) if self._model == "auto" else self._model
        dec = decompose(series.values, m, model)
        pos = [t for t, r in enumerate(dec["resid"]) if r is not None]
        res = [dec["resid"][t] for t in pos]
        centre, spread = stats.median(res), stats.mad(res)
        flags = []
        if spread:
            for t, r in zip(pos, res):
                z = 0.6745 * (r - centre) / spread
                if abs(z) > self._threshold:
                    expected = (dec["trend"][t] + dec["seasonal"][t] if model == "additive"
                                else dec["trend"][t] * dec["seasonal"][t])
                    flags.append({"time": series.label(t), "reading": series.values[t],
                                  "expected": expected, "residual": r, "modified_z": z})
        rows = [list(f.values()) for f in flags]
        return AnalysisResult("Residual anomalies", len(flags), {"flags": flags, "model": model, "residual_mad": spread}, [Table(
            "Residual anomalies (trend + season removed)",
            ["Time", "Reading", "Expected", "Residual", "Modified z"], rows,
            f"{model.capitalize()} decomposition residuals scored with 0.6745*(r - median)/MAD; flagged when "
            f"|z| > {self._threshold}. Unlike a raw z-score this ignores normal growth and seasonal peaks. "
            f"Scored {len(res)} of {len(series)} points (ends lost to the centred average).")])
