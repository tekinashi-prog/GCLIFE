"""Compare smoothers and smoother combinations with rolling-origin back-tests."""
from .pipeline import AnalysisResult
from .report import Table
from .smoothers import SeasonalNaiveSmoother
from .stats import diff, mean, stdev
from .timeseries import TimeSeries


def forecast_errors(actual, predicted):
    """Return MAE, RMSE, MAPE (%) and bias for paired actual and predicted values."""
    errors = [p - a for a, p in zip(actual, predicted)]
    n = len(errors)
    return {"mae": sum(abs(e) for e in errors) / n,
            "rmse": (sum(e * e for e in errors) / n) ** 0.5,
            "mape": 100 * sum(abs(e / a) for e, a in zip(errors, actual) if a) / n,
            "bias": sum(errors) / n}


def _diagnostics(series, smoothed):
    """Tracking error and roughness of a smoothed series against the original."""
    obs = dict(zip(series.index, series.values))
    pairs = [(obs[t], v) for t, v in zip(smoothed.index, smoothed.values)]
    fit_rmse = (sum((a - b) ** 2 for a, b in pairs) / len(pairs)) ** 0.5
    rough = None
    if len(smoothed) > 2 and len(series) > 2:
        base = stdev(diff(series.values))
        # A series with no step-to-step variation (for example a constant) has no roughness to compare.
        rough = stdev(diff(smoothed.values)) / base if base > 0 else None
    return fit_rmse, rough


def backtest(series, smoother, holdout=12, folds=3):
    """Average forecast errors over `folds` rolling origins (most recent first).

    Each fold trains on the data before a block of `holdout` points and forecasts
    that block. Callables inside combinations are re-fitted on every training set,
    so no information leaks from the test block.
    """
    runs, label = [], None
    for k in range(folds):
        end = len(series) - k * holdout
        if end - holdout < 2:
            break
        train, actual = series.slice(0, end - holdout), series.values[end - holdout:end]
        try:
            predicted = smoother.forecast(train, holdout).values
        except ValueError:
            continue
        label = label or smoother.describe()
        runs.append(forecast_errors(actual, predicted))
    if not runs:
        return None, label
    return {key: mean([r[key] for r in runs]) for key in runs[0]} | {"folds": len(runs)}, label


def compare_smoothers(series, candidates, holdout=12, folds=3, title="Smoother experiment"):
    """Rank candidate smoothers by out-of-sample RMSE and describe their smoothing.

    Args:
        series: the full TimeSeries.
        candidates: list of (name, smoother) pairs; combinations may hold callables
            that tune themselves on each training window.
        holdout: forecast horizon of each back-test fold.
        folds: number of rolling origins to average.

    Returns:
        An AnalysisResult whose value is the best method's name and whose table
        has one row per candidate (forecast columns show '-' for smoothers that
        cannot forecast).
    """
    rows = []
    for name, smoother in candidates:
        scores, params = (backtest(series, smoother, holdout, folds)
                          if smoother.supports_forecast else (None, None))
        try:
            fit_rmse, rough = _diagnostics(series, smoother.smooth(series))
        except ValueError:
            fit_rmse = rough = None
        rows.append({"name": name, "params": params or smoother.describe(), "fit_rmse": fit_rmse,
                     "rough": rough, "scores": scores, "naive": isinstance(smoother, SeasonalNaiveSmoother)})
    ranked = sorted([r for r in rows if r["scores"]], key=lambda r: r["scores"]["rmse"])
    naive = next((r["scores"]["rmse"] for r in rows if r["naive"] and r["scores"]), None)
    table_rows = []
    for rank, r in enumerate(ranked, 1):
        s = r["scores"]
        table_rows.append([rank, r["name"], r["fit_rmse"], r["rough"], s["mae"],
                           s["rmse"], s["mape"], s["bias"],
                           None if not naive else 1 - s["rmse"] / naive])
    for r in rows:
        if not r["scores"]:
            table_rows.append(["-", r["name"], r["fit_rmse"], r["rough"],
                               None, None, None, None, None])
    note = (f"Back-test: {folds} rolling origins x {holdout}-step forecasts (parameters tuned on "
            "training data only). Fit RMSE = distance between smoothed and observed series; "
            "Roughness = SD of smoothed first differences / SD of observed (lower = smoother). "
            "Skill = 1 - RMSE / seasonal-naive RMSE (positive beats the benchmark).")
    table = Table(title, ["Rank", "Method", "Fit RMSE", "Roughness",
                          "MAE", "RMSE", "MAPE %", "Bias", "Skill"], table_rows, note)
    param_table = Table(title + " - fitted parameters", ["Method", "Parameters (latest training window)"],
                        [[r["name"], r["params"]] for r in ranked + [r for r in rows if not r["scores"]]])
    best = ranked[0]["name"] if ranked else None
    return AnalysisResult("Smoother comparison", best,
                          {"ranking": [(r["name"], r["scores"]["rmse"], r["scores"]["mape"]) for r in ranked],
                           "benchmark_rmse": naive}, [table, param_table])


def holdout_table(series, smoother, holdout=12, title="Hold-out forecast"):
    """Actual versus forecast for the last `holdout` points using one smoother."""
    train, tail = series.slice(0, len(series) - holdout), series.slice(len(series) - holdout)
    forecast = smoother.forecast(train, holdout)
    rows = [[tail.label(i), a, f, f - a, 100 * (f - a) / a if a else None]
            for i, (a, f) in enumerate(zip(tail.values, forecast.values))]
    m = forecast_errors(tail.values, forecast.values)
    note = (f"{smoother.describe()} | MAE {m['mae']:.2f}, RMSE {m['rmse']:.2f}, "
            f"MAPE {m['mape']:.2f}%, bias {m['bias']:+.2f}")
    return Table(title, ["Time", "Actual", "Forecast", "Error", "Error %"], rows, note)
