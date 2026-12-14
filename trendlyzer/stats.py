"""Descriptive and inferential time-series statistics implemented from scratch.

Everything here works on plain lists of floats and uses single-pass or
sort-once algorithms (O(n) or O(n log n)) wherever possible.
"""
from math import ceil, exp, fsum, log, log2, sqrt
from .special import chi2_sf, normal_cdf, t_quantile, t_two_sided_p


# ----------------------------------------------------------------- central tendency
def mean(v):
    """Arithmetic mean using compensated summation."""
    return fsum(v) / len(v)


def median(v):
    """Middle value (average of the two middle values for even n)."""
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def quantile(v, q, presorted=False):
    """Quantile with linear interpolation between order statistics."""
    s = v if presorted else sorted(v)
    pos = q * (len(s) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def trimmed_mean(v, proportion=0.1):
    """Mean after cutting `proportion` of the data from each tail."""
    s = sorted(v)
    cut = int(proportion * len(s))
    return mean(s[cut:len(s) - cut])


def geometric_mean(v):
    """Geometric mean (all values must be positive); None otherwise."""
    return exp(fsum(log(x) for x in v) / len(v)) if all(x > 0 for x in v) else None


def harmonic_mean(v):
    """Harmonic mean (all values must be positive); None otherwise."""
    return len(v) / fsum(1 / x for x in v) if all(x > 0 for x in v) else None


def mode(v):
    """Return (mode, kind). Uses exact repeats; falls back to the modal histogram bin.

    Continuous readings rarely repeat, so when no value occurs twice the data is
    grouped into Sturges bins and the centre of the fullest bin is returned.
    """
    counts = {}
    for x in v:
        counts[x] = counts.get(x, 0) + 1
    top = max(counts.values())
    if top > 1:
        return min(x for x, c in counts.items() if c == top), "exact"
    lo, hi = min(v), max(v)
    bins = ceil(log2(len(v))) + 1
    width = (hi - lo) / bins or 1.0
    tally = [0] * bins
    for x in v:
        tally[min(int((x - lo) / width), bins - 1)] += 1
    k = tally.index(max(tally))
    return lo + (k + 0.5) * width, "binned"


# ------------------------------------------------------------------ spread and shape
def variance(v, ddof=0):
    """Variance via Welford's single-pass algorithm (numerically stable)."""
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
    return fsum(((x - m) / s) ** 3 for x in v) / len(v) if s else 0.0


def kurtosis(v):
    """Excess kurtosis g2 (population moments; 0 for a normal distribution)."""
    m, s = mean(v), stdev(v)
    return fsum(((x - m) / s) ** 4 for x in v) / len(v) - 3.0 if s else 0.0


def diff(v, lag=1):
    """Lagged differences v[t] - v[t-lag]."""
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


def pacf(rho):
    """Partial autocorrelations from ACF values by Durbin-Levinson recursion."""
    out, phi_prev = [1.0], []
    for k in range(1, len(rho)):
        if k == 1:
            phi = [rho[1]]
        else:
            num = rho[k] - fsum(phi_prev[j] * rho[k - 1 - j] for j in range(k - 1))
            den = 1.0 - fsum(phi_prev[j] * rho[j + 1] for j in range(k - 1))
            last = num / den if den else 0.0
            phi = [phi_prev[j] - last * phi_prev[k - 2 - j] for j in range(k - 1)] + [last]
        out.append(phi[-1])
        phi_prev = phi
    return out


def ljung_box(rho, n, lags):
    """Ljung-Box Q statistic and p-value for the first `lags` autocorrelations."""
    q = n * (n + 2) * fsum(rho[k] ** 2 / (n - k) for k in range(1, lags + 1))
    return q, chi2_sf(q, lags)


def detect_period(v, max_period=None):
    """Guess the seasonal period from the ACF peak of the first-differenced series.

    Differencing removes the trend so that seasonal peaks stand out. Returns
    None when no peak clears the 95% significance band.
    """
    d = diff(v)
    max_period = max_period or len(d) // 3
    if max_period < 3:
        return None
    r = acf(d, max_period + 1)
    band = 1.96 / sqrt(len(d))
    peaks = [k for k in range(2, max_period + 1)
             if r[k] > band and r[k] >= r[k - 1] and r[k] >= r[k + 1]]
    return max(peaks, key=lambda k: r[k]) if peaks else None


# ---------------------------------------------------------------------- regression
def linear_regression(x, y, level=0.95):
    """Ordinary least squares line with full inference (closed form, O(n))."""
    n = len(x)
    if n < 2 or n != len(y):
        raise ValueError("Regression requires at least two matched pairs.")
    mx, my = mean(x), mean(y)
    sxx = fsum((a - mx) ** 2 for a in x)
    sxy = fsum((a - mx) * (b - my) for a, b in zip(x, y))
    syy = fsum((b - my) ** 2 for b in y)
    if not sxx:
        raise ValueError("Regression requires variation in the predictor.")
    slope = sxy / sxx
    intercept = my - slope * mx
    sse = max(syy - slope * sxy, 0.0)
    out = {"slope": slope, "intercept": intercept, "n": n,
           "r2": 1 - sse / syy if syy else 0.0}
    if min(y) == max(y):
        return dict(out, slope=0.0, intercept=y[0], r2=None, se=None, t=None, p=None, ci=None, rmse=0.0)
    if n > 2:
        se = sqrt(sse / (n - 2) / sxx)
        t = slope / se if se else (float("inf") if slope > 0 else -float("inf"))
        crit = t_quantile(0.5 + level / 2, n - 2)
        out.update(se=se, t=t, p=t_two_sided_p(t, n - 2) if se else 0.0,
                   ci=(slope - crit * se, slope + crit * se),
                   rmse=sqrt(sse / (n - 2)))
    return out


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


# ------------------------------------------------------------------- Mann-Kendall
def _mk_core(vals):
    """Return S, variance of S and the number of tied pairs for one group."""
    n = len(vals)
    s = 0
    for i in range(n - 1):
        vi = vals[i]
        for j in range(i + 1, n):
            d = vals[j] - vi
            s += (d > 0) - (d < 0)
    ties = {}
    for x in vals:
        ties[x] = ties.get(x, 0) + 1
    var = (n * (n - 1) * (2 * n + 5) - sum(t * (t - 1) * (2 * t + 5) for t in ties.values())) / 18
    return s, var, sum(t * (t - 1) // 2 for t in ties.values())


def mann_kendall(values, times, period=None, alpha=0.05):
    """Mann-Kendall monotonic trend test with Sen's slope.

    With `period` the seasonal version (Hirsch et al.) is used: S is computed
    inside each season and then summed, so repeating seasonal swings cannot
    masquerade as a trend. Sen's slope is the median of all pairwise slopes.
    """
    groups = [list(range(g, len(values), period)) for g in range(period)] if period \
        else [list(range(len(values)))]
    s_total, var_total = 0, 0.0
    slopes, pairs, tied = [], 0, 0
    for idx in groups:
        if len(idx) < 2:
            continue
        s, var, tie_pairs = _mk_core([values[i] for i in idx])
        s_total += s
        var_total += var
        tied += tie_pairs
        pairs += len(idx) * (len(idx) - 1) // 2
        for a in range(len(idx) - 1):
            for b in range(a + 1, len(idx)):
                slopes.append((values[idx[b]] - values[idx[a]]) / (times[idx[b]] - times[idx[a]]))
    z = 0.0 if s_total == 0 or var_total <= 0 else (s_total - (1 if s_total > 0 else -1)) / sqrt(var_total)
    p = 2 * (1 - normal_cdf(abs(z)))
    verdict = "no significant trend" if p >= alpha else ("increasing" if z > 0 else "decreasing")
    return {"S": s_total, "var_S": var_total, "z": z, "p": p, "tau": s_total / sqrt(pairs * (pairs - tied)) if pairs > tied else 0.0,
            "sen_slope": median(slopes) if slopes else 0.0, "verdict": verdict, "seasonal": bool(period)}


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
