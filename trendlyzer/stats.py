"""Manual descriptive statistics, seasonal decomposition and unit-root testing."""
from math import ceil, fsum, log, sqrt


def mean(v):
    """Arithmetic mean using compensated summation."""
    if not v:
        raise ValueError("Empty sequence.")
    return fsum(v) / len(v)


def median(v):
    """Middle value (average of the two middle values for even n)."""
    if not v:
        raise ValueError("Empty sequence.")
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def variance(v, ddof=0):
    """Variance via Welford's single-pass algorithm (numerically stable)."""
    if not 0 <= ddof < len(v):
        raise ValueError("Too few observations for this variance.")
    m = m2 = 0.0
    for i, x in enumerate(v, 1):
        d = x - m
        m += d / i
        m2 += d * (x - m)
    return m2 / (len(v) - ddof)


def stdev(v, ddof=0):
    """Standard deviation (ddof=1 gives the sample version)."""
    return sqrt(variance(v, ddof))


def mad(v):
    """Median absolute deviation from the median (robust spread)."""
    c = median(v)
    return median([abs(x - c) for x in v])


def skewness(v):
    """Fisher-Pearson skewness g1 (population moments)."""
    m, s = mean(v), stdev(v)
    return fsum(((x - m) / s) ** 3 for x in v) / len(v) if s else None


def kurtosis(v):
    """Excess kurtosis g2 (population moments; 0 for a normal distribution)."""
    m, s = mean(v), stdev(v)
    return fsum(((x - m) / s) ** 4 for x in v) / len(v) - 3.0 if s else None


def diff(v, lag=1):
    """Lagged differences v[t] - v[t-lag]."""
    if type(lag) is not int or lag < 1:
        raise ValueError("Use a positive integer lag.")
    return [v[i] - v[i - lag] for i in range(lag, len(v))]


# ------------------------------------------------------------------ autocorrelation
def acf(v, nlags):
    """Sample autocorrelations r_0..r_nlags (r_0 = 1)."""
    n, m = len(v), mean(v)
    d = [x - m for x in v]
    denom = fsum(x * x for x in d)
    if denom == 0:
        return [1.0] + [0.0] * nlags
    return [fsum(d[t] * d[t - k] for t in range(k, n)) / denom for k in range(nlags + 1)]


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


def _gauss_jordan_inverse(a):
    """Invert a small square matrix with partial pivoting."""
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-12:
            raise ValueError("Design matrix is singular.")
        m[c], m[p] = m[p], m[c]
        piv = m[c][c]
        m[c] = [x / piv for x in m[c]]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [row[n:] for row in m]


def ols(X, y):
    """Multiple regression by the normal equations. Returns beta, RSS and (X'X)^-1."""
    k = len(X[0])
    xtx = [[fsum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    inv = _gauss_jordan_inverse(xtx)
    xty = [fsum(r[i] * t for r, t in zip(X, y)) for i in range(k)]
    beta = [fsum(inv[i][j] * xty[j] for j in range(k)) for i in range(k)]
    rss = fsum((t - fsum(b * x for b, x in zip(beta, r))) ** 2 for r, t in zip(X, y))
    return beta, rss, inv


# ------------------------------------------------------------------ Dickey-Fuller
_ADF_CRIT = {"c": (-3.43, -2.86, -2.57), "ct": (-3.96, -3.41, -3.13)}


def _adf_fit(y, lag, start, regression):
    """Fit the ADF regression using observations t = start..n-1."""
    dy = diff(y)
    X, target = [], []
    for t in range(start, len(y)):          # dy index t-1 corresponds to y[t]
        row = [1.0]
        if regression == "ct":
            row.append(float(t))
        row.append(y[t - 1])
        row.extend(dy[t - 1 - j] for j in range(1, lag + 1))
        X.append(row)
        target.append(dy[t - 1])
    beta, rss, inv = ols(X, target)
    return beta, rss, inv, len(target)


def adf_test(y, max_lag=None, regression="c"):
    """Augmented Dickey-Fuller unit-root test with AIC lag selection.

    Null hypothesis: the series has a unit root (non-stationary). The test
    statistic is compared with asymptotic MacKinnon critical values.
    """
    y, n = list(y), len(y)
    if regression not in ("c", "ct") or n < (5 if regression == "ct" else 4):
        raise ValueError("ADF requires enough readings for a constant or trend regression.")
    if max_lag is not None and (type(max_lag) is not int or max_lag < 0):
        raise ValueError("ADF max_lag must be a nonnegative integer.")
    ntrend = 1 if regression == "c" else 2
    if max_lag is None:
        max_lag = ceil(12.0 * (n / 100.0) ** 0.25)
    max_lag = max(0, min(n // 2 - ntrend - 1, max_lag))
    best_lag, best_aic = 0, float("inf")
    for lag in range(max_lag + 1):          # compare lags on one common sample
        _, rss, _, m = _adf_fit(y, lag, max_lag + 1, regression)
        aic = m * log(rss / m) + 2 * (ntrend + 1 + lag)
        if aic < best_aic:
            best_lag, best_aic = lag, aic
    beta, rss, inv, m = _adf_fit(y, best_lag, best_lag + 1, regression)
    gamma_pos = ntrend
    if m <= len(beta) or rss <= 0 or inv[gamma_pos][gamma_pos] <= 0:
        raise ValueError("ADF inference is undefined for this series.")
    sigma2 = rss / (m - len(beta))
    stat = beta[gamma_pos] / sqrt(sigma2 * inv[gamma_pos][gamma_pos])
    c1, c5, c10 = _ADF_CRIT[regression]
    return {"stat": stat, "lag": best_lag, "nobs": m, "crit_1": c1, "crit_5": c5, "crit_10": c10,
            "stationary": stat < c5}


def components(values, period):
    """Choose the decomposition with less relative residual noise."""
    add = decompose(values, period)
    if min(values) <= 0:
        return add
    mul = decompose(values, period, "multiplicative")
    trend = [v for v in add["trend"] if v is not None]
    noise = stdev([v for v in add["resid"] if v is not None]) / mean(trend)
    ratio_noise = stdev([v for v in mul["resid"] if v is not None])
    return mul if ratio_noise < noise else add


def seasonal_strength(d):
    """Fraction of detrended variation explained by the seasonal pattern."""
    noise, combined = [], []
    for s, r in zip(d["seasonal"], d["resid"]):
        if r is None:
            continue
        if d["model"] == "multiplicative":
            s, r = log(s), log(r)
        noise.append(r)
        combined.append(s+r)
    total = variance(combined)
    return max(0, 1-variance(noise)/total) if total else 0
