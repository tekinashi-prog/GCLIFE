"""Classical seasonal decomposition (additive or multiplicative)."""
from math import fsum, log
from .stats import mean, stdev, variance


def centered_moving_average(values, window):
    """Centered moving average in O(n); even windows use the 2 x m convention.

    Returns a list the same length as `values` with None where the window does
    not fit (the first and last window // 2 positions).
    """
    n = len(values)
    out = [None] * n
    prefix = [0.0]
    for x in values:
        prefix.append(prefix[-1] + x)
    half = window // 2
    if window % 2:
        for t in range(half, n - half):
            out[t] = (prefix[t + half + 1] - prefix[t - half]) / window
    else:
        for t in range(half, n - half):
            first = prefix[t + half] - prefix[t - half]
            second = prefix[t + half + 1] - prefix[t - half + 1]
            out[t] = (first + second) / (2 * window)
    return out


def seasonal_indices(values, period, model="additive"):
    """Per-position seasonal indices from the detrended series (normalised)."""
    trend = centered_moving_average(values, period)
    sums, counts = [0.0] * period, [0] * period
    for t, (y, tr) in enumerate(zip(values, trend)):
        if tr is not None:
            sums[t % period] += y - tr if model == "additive" else y / tr
            counts[t % period] += 1
    raw = [s / c for s, c in zip(sums, counts)]
    if model == "additive":
        centre = mean(raw)
        return [r - centre for r in raw]
    centre = mean(raw)
    return [r / centre for r in raw]


def decompose(values, period, model="additive"):
    """Split a series into trend, seasonal and residual components."""
    if period < 2 or len(values) < 2 * period:
        raise ValueError("Decomposition needs a period of at least 2 and two full cycles.")
    if model == "multiplicative" and min(values) <= 0:
        raise ValueError("Multiplicative decomposition needs strictly positive readings.")
    trend = centered_moving_average(values, period)
    idx = seasonal_indices(values, period, model)
    seasonal = [idx[t % period] for t in range(len(values))]
    resid = [None if tr is None else
             (y - tr - s if model == "additive" else y / (tr * s))
             for y, tr, s in zip(values, trend, seasonal)]
    return {"model": model, "period": period, "trend": trend, "seasonal": seasonal,
            "indices": idx, "resid": resid}


def choose_model(values, period):
    """Pick additive or multiplicative by comparing relative residual noise."""
    add, mul = decompose(values, period, "additive"), None
    if min(values) <= 0:
        return "additive"
    mul = decompose(values, period, "multiplicative")
    tr = [t for t in add["trend"] if t is not None]
    add_noise = stdev([r for r in add["resid"] if r is not None]) / mean(tr)
    mul_noise = stdev([r for r in mul["resid"] if r is not None])
    return "multiplicative" if mul_noise < add_noise else "additive"


def _share(var_noise, var_total):
    """Return 1 - noise / total, or 0 when there is no variation to explain.

    A perfectly constant or perfectly repeating series has zero variance in a
    component, so the ratio is undefined. "No variation" means "no trend (or no
    season) to measure", so the strength is reported as 0.
    """
    return max(0.0, 1 - var_noise / var_total) if var_total > 0 else 0.0


def strengths(dec):
    """Hyndman's trend and seasonal strength measures (0 = none, 1 = perfect).

    Multiplicative components are compared on the log scale, where the
    decomposition is additive.
    """
    keep = [t for t, r in enumerate(dec["resid"]) if r is not None]
    if dec["model"] == "additive":
        t_, s_, r_ = ([dec[k][i] for i in keep] for k in ("trend", "seasonal", "resid"))
    else:
        t_ = [log(dec["trend"][i]) for i in keep]
        s_ = [log(dec["seasonal"][i]) for i in keep]
        r_ = [log(dec["resid"][i]) for i in keep]
    var_r = variance(r_)
    ft = _share(var_r, variance([a + b for a, b in zip(t_, r_)]))
    fs = _share(var_r, variance([a + b for a, b in zip(s_, r_)]))
    return ft, fs
