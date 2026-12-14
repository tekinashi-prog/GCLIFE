"""Smoothing and forecasting methods for regularly spaced readings.

Single smoothers: MovingAverageSmoother, WeightedMovingAverageSmoother,
ExponentialSmoother, DoubleExponentialSmoother (Holt), HoltWintersSmoother and
the SeasonalNaiveSmoother benchmark. TunedSmoother re-fits a
smoother on whatever data it receives, and the combination smoothers
(ChainedSmoother, BlendedSmoother, DeseasonalizedSmoother) join them into
larger experiments.
Smoothers that can extrapolate also provide forecast().
"""
from abc import ABC, abstractmethod
from functools import lru_cache
from itertools import accumulate
from math import fsum
from .decomposition import seasonal_indices
from .optimize import nelder_mead
from .stats import mean
from .timeseries import TimeSeries
from .utils import finite_number


def _future(series, steps, values):
    """Wrap forecast values with the time points that follow the series."""
    last, step = series.index[-1], series.step
    return TimeSeries(values, [last + step * (k + 1) for k in range(steps)])


def _check_steps(steps):
    """Validate a forecast horizon."""
    if type(steps) is not int or steps < 1:
        raise ValueError("Steps must be a positive integer.")


def _resolve(part, series):
    """Return a smoother; a callable is invoked with the series it will receive.

    This lets combinations tune a component (for example ExponentialSmoother.fit)
    on exactly the data that component will see.
    """
    return part if isinstance(part, BaseSmoother) else part(series)


class BaseSmoother(ABC):
    """Define the interface for all smoothers."""

    supports_forecast = False

    @abstractmethod
    def smooth(self, series):
        """Return a new series of smoothed readings."""

    def forecast(self, series, steps):
        """Extrapolate `steps` future readings (only for forecasting smoothers)."""
        raise NotImplementedError(f"{type(self).__name__} cannot forecast.")

    def describe(self):
        """Return a short text with the method name and its parameters."""
        return type(self).__name__


class MovingAverageSmoother(BaseSmoother):
    """Average consecutive full windows (trailing)."""

    supports_forecast = True

    def __init__(self, window=3):
        """Choose a positive whole-number window."""
        if type(window) is not int or window < 1:
            raise ValueError("Window must be a positive integer.")
        self._window = window

    @property
    def window(self):
        """Return the number of observations per window."""
        return self._window

    def smooth(self, series):
        """Place each average at its window's last time point (running sums, O(n))."""
        if self.window > len(series):
            raise ValueError("Window exceeds the number of observations.")
        total = [0] + list(accumulate(series.values))
        w = self.window
        values = [(total[end] - total[end - w]) / w for end in range(w, len(series) + 1)]
        return TimeSeries(values, series.index[w - 1:])

    def forecast(self, series, steps):
        """Repeat the latest moving average (a flat forecast)."""
        _check_steps(steps)
        return _future(series, steps, [self.smooth(series).values[-1]] * steps)

    def describe(self):
        """Return e.g. 'MA(3)'."""
        return f"MA({self.window})"


class WeightedMovingAverageSmoother(BaseSmoother):
    """Average windows with chosen weights (oldest weight first)."""

    supports_forecast = True

    def __init__(self, window=3, weights=None):
        """Use linearly rising weights 1..window unless weights are given."""
        if type(window) is not int or window < 1:
            raise ValueError("Window must be a positive integer.")
        weights = list(range(1, window + 1)) if weights is None else list(weights)
        if len(weights) != window or not all(finite_number(w) and w >= 0 for w in weights) \
                or not sum(weights):
            raise ValueError("Supply one nonnegative weight per window position.")
        self._window = window
        total = fsum(weights)
        self._weights = tuple(w / total for w in weights)

    @property
    def window(self):
        """Return the number of observations per window."""
        return self._window

    @property
    def weights(self):
        """Return the normalised weights, oldest first."""
        return self._weights

    def smooth(self, series):
        """Place each weighted average at its window's last time point."""
        w = self.window
        if w > len(series):
            raise ValueError("Window exceeds the number of observations.")
        v = series.values
        values = [fsum(a * b for a, b in zip(self._weights, v[end - w:end]))
                  for end in range(w, len(v) + 1)]
        return TimeSeries(values, series.index[w - 1:])

    def forecast(self, series, steps):
        """Repeat the latest weighted average."""
        _check_steps(steps)
        return _future(series, steps, [self.smooth(series).values[-1]] * steps)

    def describe(self):
        """Return e.g. 'WMA(3)'."""
        return f"WMA({self.window})"


# ------------------------------------------------------------ exponential family
def _ema_sse(values, alpha):
    """One-step-ahead squared error of simple exponential smoothing."""
    level, sse = values[0], 0.0
    for y in values[1:]:
        e = y - level
        sse += e * e
        level += alpha * e
    return sse


def _holt_run(values, alpha, beta, phi):
    """Run Holt's linear method; returns sse, filtered levels, final level and trend."""
    level, trend = values[0], values[1] - values[0] if len(values) > 1 else 0.0
    filtered, sse = [level], 0.0
    for y in values[1:]:
        pred = level + phi * trend
        e = y - pred
        sse += e * e
        new = pred + alpha * e
        trend = phi * trend + beta * (new - level - phi * trend)
        level = new
        filtered.append(level)
    return sse, filtered, level, trend


def _hw_run(values, m, mult, alpha, beta, gamma):
    """Run Holt-Winters; returns sse, filtered values, level, trend and seasonals."""
    first, second = mean(values[:m]), mean(values[m:2 * m])
    trend = (second - first) / m
    level = first - trend * ((m - 1) / 2 + 1)            # level just before t = 0
    seas = [(values[i] / (first + trend * (i - (m - 1) / 2))) if mult
            else values[i] - (first + trend * (i - (m - 1) / 2)) for i in range(m)]
    filtered, sse = [], 0.0
    for t, y in enumerate(values):
        s, base = seas[t % m], level + trend
        pred = base * s if mult else base + s
        if t >= m:
            sse += (y - pred) ** 2
        new = alpha * (y / s if mult else y - s) + (1 - alpha) * base
        trend = beta * (new - level) + (1 - beta) * trend
        seas[t % m] = gamma * (y / base if mult else y - base) + (1 - gamma) * s
        level = new
        filtered.append(level * seas[t % m] if mult else level + seas[t % m])
    return sse, filtered, level, trend, seas


@lru_cache(maxsize=256)
def _fit_ema(values):
    """Find the alpha with the smallest one-step error (cached by data)."""
    best = min((_ema_sse(values, a / 100), a / 100) for a in range(1, 101, 3))
    point, _ = nelder_mead(lambda p: _ema_sse(values, p[0]), [best[1]], [(0.001, 1.0)], max_iter=60)
    return point[0]


@lru_cache(maxsize=256)
def _fit_holt(values, damped):
    """Tune Holt's alpha, beta (and phi when damped) by Nelder-Mead."""
    bounds = [(0.001, 0.999), (0.001, 0.999)] + ([(0.8, 0.98)] if damped else [])
    cost = lambda p: _holt_run(values, p[0], p[1], p[2] if damped else 1.0)[0]
    starts = [[0.3, 0.1, 0.9], [0.8, 0.3, 0.95]]
    runs = [nelder_mead(cost, s[:len(bounds)], bounds, max_iter=150) for s in starts]
    return min(runs, key=lambda r: r[1])[0]


@lru_cache(maxsize=256)
def _fit_hw(values, m, mult):
    """Tune Holt-Winters alpha, beta, gamma by Nelder-Mead from two starts."""
    bounds = [(0.001, 0.999)] * 3
    cost = lambda p: _hw_run(values, m, mult, *p)[0]
    runs = [nelder_mead(cost, s, bounds, max_iter=120) for s in ([0.3, 0.05, 0.2], [0.7, 0.01, 0.6])]
    return min(runs, key=lambda r: r[1])[0]


class ExponentialSmoother(BaseSmoother):
    """Blend each new reading with the previous smoothed value."""

    supports_forecast = True

    def __init__(self, alpha=0.5):
        """Choose a weight greater than zero and at most one."""
        if not finite_number(alpha) or not 0 < alpha <= 1:
            raise ValueError("Alpha must be in (0, 1].")
        self._alpha = alpha

    @property
    def alpha(self):
        """Return the weight on the newest reading."""
        return self._alpha

    @classmethod
    def fit(cls, series):
        """Return a smoother whose alpha minimises one-step-ahead squared error."""
        return cls(_fit_ema(series.values))

    def smooth(self, series):
        """Start with the first reading and preserve all time points."""
        values = [series[0]]
        for current in series.values[1:]:
            values.append(self.alpha * current + (1 - self.alpha) * values[-1])
        return TimeSeries(values, series.index)

    def forecast(self, series, steps):
        """Repeat the last smoothed value (a flat forecast)."""
        _check_steps(steps)
        return _future(series, steps, [self.smooth(series).values[-1]] * steps)

    def describe(self):
        """Return e.g. 'EMA(a=0.50)'."""
        return f"EMA(a={self.alpha:.2f})"


class DoubleExponentialSmoother(BaseSmoother):
    """Holt's linear method: smooth the level and the trend (optionally damped)."""

    supports_forecast = True

    def __init__(self, alpha=0.5, beta=0.1, phi=1.0):
        """Set level weight alpha, trend weight beta and damping phi in (0, 1]."""
        for name, v, lo in (("alpha", alpha, 0), ("beta", beta, 0), ("phi", phi, 0)):
            if not finite_number(v) or not lo < v <= 1:
                raise ValueError(f"{name} must be in (0, 1].")
        self._alpha, self._beta, self._phi = alpha, beta, phi

    @classmethod
    def fit(cls, series, damped=False):
        """Tune alpha and beta (and phi if damped) on one-step-ahead error."""
        p = _fit_holt(series.values, damped)
        return cls(p[0], p[1], p[2] if damped else 1.0)

    def smooth(self, series):
        """Return the filtered level at every time point."""
        if len(series) < 2:
            raise ValueError("Holt smoothing needs at least two readings.")
        return TimeSeries(_holt_run(series.values, self._alpha, self._beta, self._phi)[1], series.index)

    def forecast(self, series, steps):
        """Extend the (damped) linear trend from the final level."""
        _check_steps(steps)
        _, _, level, trend = _holt_run(series.values, self._alpha, self._beta, self._phi)
        out, damp = [], 0.0
        for k in range(1, steps + 1):
            damp += self._phi ** k
            out.append(level + damp * trend)
        return _future(series, steps, out)

    def describe(self):
        """Return e.g. 'Holt(a=0.80, b=0.10)'."""
        extra = f", phi={self._phi:.2f}" if self._phi != 1 else ""
        return f"Holt(a={self._alpha:.2f}, b={self._beta:.2f}{extra})"


class HoltWintersSmoother(BaseSmoother):
    """Triple exponential smoothing: level, trend and a repeating seasonal pattern."""

    supports_forecast = True

    def __init__(self, period, alpha=0.3, beta=0.05, gamma=0.2, seasonal="additive"):
        """Set the season length, the three weights and the seasonal form."""
        if type(period) is not int or period < 2:
            raise ValueError("Period must be an integer of at least 2.")
        for name, v in (("alpha", alpha), ("beta", beta), ("gamma", gamma)):
            if not finite_number(v) or not 0 <= v <= 1:
                raise ValueError(f"{name} must be in [0, 1].")
        if seasonal not in ("additive", "multiplicative"):
            raise ValueError("Seasonal must be 'additive' or 'multiplicative'.")
        self._m, self._p, self._seasonal = period, (alpha, beta, gamma), seasonal

    @classmethod
    def fit(cls, series, period, seasonal="additive"):
        """Tune alpha, beta and gamma by minimising one-step-ahead squared error.

        Raises ValueError, like smooth() and forecast(), when the series has
        fewer than two full seasons or (multiplicative) a non-positive reading.
        """
        if len(series) < 2 * period:
            raise ValueError("Holt-Winters needs at least two full seasons.")
        if seasonal == "multiplicative" and min(series.values) <= 0:
            raise ValueError("Multiplicative seasonality needs strictly positive readings.")
        p = _fit_hw(series.values, period, seasonal == "multiplicative")
        return cls(period, *p, seasonal=seasonal)

    def _run(self, series):
        """Validate length and run the recursion."""
        if len(series) < 2 * self._m:
            raise ValueError("Holt-Winters needs at least two full seasons.")
        mult = self._seasonal == "multiplicative"
        if mult and min(series.values) <= 0:
            raise ValueError("Multiplicative seasonality needs strictly positive readings.")
        return _hw_run(series.values, self._m, mult, *self._p)

    def smooth(self, series):
        """Return the filtered level combined with the seasonal component."""
        return TimeSeries(self._run(series)[1], series.index)

    def forecast(self, series, steps):
        """Project level and trend forward and reapply the seasonal pattern."""
        _check_steps(steps)
        _, _, level, trend, seas = self._run(series)
        n, mult = len(series), self._seasonal == "multiplicative"
        out = []
        for h in range(1, steps + 1):
            base, s = level + h * trend, seas[(n - 1 + h) % self._m]
            out.append(base * s if mult else base + s)
        return _future(series, steps, out)

    def describe(self):
        """Return e.g. 'HW-mult(a=0.3, b=0.0, g=0.6)'."""
        a, b, g = self._p
        return f"HW-{self._seasonal[:4]}(a={a:.2f}, b={b:.2f}, g={g:.2f})"


class SeasonalNaiveSmoother(BaseSmoother):
    """Benchmark: the forecast repeats the last full season; smoothing is the identity."""

    supports_forecast = True

    def __init__(self, period):
        """Set the season length."""
        if type(period) is not int or period < 1:
            raise ValueError("Period must be a positive integer.")
        self._m = period

    def smooth(self, series):
        """Return the series unchanged."""
        return series.slice()

    def forecast(self, series, steps):
        """Repeat the most recent season."""
        _check_steps(steps)
        if len(series) < self._m:
            raise ValueError("Series is shorter than one season.")
        tail = series.values[-self._m:]
        return _future(series, steps, [tail[k % self._m] for k in range(steps)])

    def describe(self):
        """Return e.g. 'SeasonalNaive(12)'."""
        return f"SeasonalNaive({self._m})"


# ----------------------------------------------------------------- combinations
class _Combination(BaseSmoother):
    """Shared bookkeeping for smoothers built from other smoothers."""

    def __init__(self):
        """Remember the components resolved in the latest call for describe()."""
        self._last = None

    def _label(self, parts):
        """Describe components; unresolved callables are shown as 'fitted'."""
        return [p.describe() if isinstance(p, BaseSmoother) else "fitted" for p in parts]


class ChainedSmoother(_Combination):
    """Apply smoothers one after another (for example MA, then exponential)."""

    def __init__(self, stages):
        """Accept at least two smoothers or callables that build one from a series."""
        super().__init__()
        self._stages = tuple(stages)
        if len(self._stages) < 2:
            raise ValueError("A chain needs at least two stages.")

    @property
    def supports_forecast(self):
        """A chain forecasts when its final stage can."""
        last = self._stages[-1]
        return not isinstance(last, BaseSmoother) or last.supports_forecast

    def _pipe(self, series, upto):
        """Run the first `upto` stages and return the result and resolved stages."""
        current, used = series, []
        for stage in self._stages[:upto]:
            s = _resolve(stage, current)
            used.append(s)
            current = s.smooth(current)
        return current, used

    def smooth(self, series):
        """Feed each stage's output into the next."""
        out, self._last = self._pipe(series, len(self._stages))
        return out

    def forecast(self, series, steps):
        """Pre-smooth with all but the last stage, then forecast with the last."""
        pre, used = self._pipe(series, len(self._stages) - 1)
        final = _resolve(self._stages[-1], pre)
        self._last = used + [final]
        return final.forecast(pre, steps)

    def describe(self):
        """Return e.g. 'MA(3) > EMA(a=0.40)'."""
        return " > ".join(self._label(self._last or self._stages))


class BlendedSmoother(_Combination):
    """Weighted average of several smoothers evaluated on the same series."""

    def __init__(self, parts, weights=None):
        """Combine smoothers (or callables); weights default to equal."""
        super().__init__()
        self._parts = tuple(parts)
        if len(self._parts) < 2:
            raise ValueError("A blend needs at least two smoothers.")
        weights = [1.0] * len(self._parts) if weights is None else list(weights)
        if len(weights) != len(self._parts) or any(w < 0 for w in weights) or not sum(weights):
            raise ValueError("Supply one nonnegative weight per smoother.")
        self._weights = [w / sum(weights) for w in weights]

    @property
    def supports_forecast(self):
        """A blend forecasts when every component can."""
        return all(not isinstance(p, BaseSmoother) or p.supports_forecast for p in self._parts)

    def _combine(self, outputs):
        """Average outputs over the time points they share."""
        common = sorted(set.intersection(*(set(o.index) for o in outputs)))
        maps = [dict(zip(o.index, o.values)) for o in outputs]
        return TimeSeries([fsum(w * m[t] for w, m in zip(self._weights, maps)) for t in common], common)

    def smooth(self, series):
        """Blend component smoothings on their common time points."""
        self._last = [_resolve(p, series) for p in self._parts]
        return self._combine([p.smooth(series) for p in self._last])

    def forecast(self, series, steps):
        """Blend component forecasts."""
        self._last = [_resolve(p, series) for p in self._parts]
        return self._combine([p.forecast(series, steps) for p in self._last])

    def describe(self):
        """Return e.g. 'Blend[HW-addi + Holt]'."""
        names = self._label(self._last or self._parts)
        return "Blend[" + " + ".join(f"{w:.0%} {n}" if len(set(self._weights)) > 1 else n
                                      for w, n in zip(self._weights, names)) + "]"


class DeseasonalizedSmoother(_Combination):
    """Remove seasonality, smooth the adjusted series, then restore seasonality."""

    def __init__(self, base, period, model="multiplicative"):
        """Wrap a smoother (or callable) with classical seasonal adjustment."""
        super().__init__()
        if type(period) is not int or period < 2:
            raise ValueError("Period must be an integer of at least 2.")
        if model not in ("additive", "multiplicative"):
            raise ValueError("Model must be 'additive' or 'multiplicative'.")
        self._base, self._m, self._model = base, period, model

    @property
    def supports_forecast(self):
        """Forecasts when the wrapped smoother can."""
        return not isinstance(self._base, BaseSmoother) or self._base.supports_forecast

    def _adjust(self, series):
        """Return the adjusted series and a function mapping time to seasonal index."""
        if len(series) < 2 * self._m:
            raise ValueError("Seasonal adjustment needs at least two full seasons.")
        mult = self._model == "multiplicative"
        idx = seasonal_indices(series.values, self._m, self._model)
        t0, step = series.index[0], series.step
        at = lambda t: idx[int(round((t - t0) / step)) % self._m]
        adjusted = [y / at(t) if mult else y - at(t) for y, t in zip(series.values, series.index)]
        return TimeSeries(adjusted, series.index), at

    def _restore(self, out, at):
        """Reapply the seasonal index to a smoothed or forecast series."""
        mult = self._model == "multiplicative"
        return TimeSeries([v * at(t) if mult else v + at(t) for v, t in zip(out.values, out.index)],
                          out.index)

    def smooth(self, series):
        """Smooth the adjusted series and add seasonality back."""
        adjusted, at = self._adjust(series)
        self._last = [_resolve(self._base, adjusted)]
        return self._restore(self._last[0].smooth(adjusted), at)

    def forecast(self, series, steps):
        """Forecast the adjusted series and add seasonality back."""
        adjusted, at = self._adjust(series)
        self._last = [_resolve(self._base, adjusted)]
        return self._restore(self._last[0].forecast(adjusted, steps), at)

    def describe(self):
        """Return e.g. 'Deseason[mult] > Holt(...)'."""
        return f"Deseason[{self._model[:4]}] > " + self._label(self._last or [self._base])[0]


class TunedSmoother(BaseSmoother):
    """Re-fit a smoother on every series it receives (keeps back-tests leak-free)."""

    supports_forecast = True

    def __init__(self, factory):
        """Give a callable that builds a fitted smoother from a series.

        Example: TunedSmoother(lambda s: HoltWintersSmoother.fit(s, 12, "additive")).
        """
        self._factory, self._last = factory, None

    def _fitted(self, series):
        """Fit on this series and remember the result for describe()."""
        self._last = self._factory(series)
        return self._last

    def smooth(self, series):
        """Smooth with a smoother fitted on this series."""
        return self._fitted(series).smooth(series)

    def forecast(self, series, steps):
        """Forecast with a smoother fitted on this series."""
        return self._fitted(series).forecast(series, steps)

    def describe(self):
        """Describe the most recently fitted smoother."""
        return self._last.describe() if self._last else "tuned"
