"""Ready-made end-to-end report: descriptive analytics plus a smoother experiment."""
from .validation import ForecastStudy
from .profiles import CyclicityAnalyzer, compare_profiles
from .evaluation import compare_smoothers, holdout_table, mape_text, _windows
from .pipeline import AnalysisPipeline, smoothed_table
from .report import Report, Table, format_p
from .smoothers import (BlendedSmoother, ChainedSmoother, DeseasonalizedSmoother,
                        DoubleExponentialSmoother, ExponentialSmoother, HoltWintersSmoother,
                        MovingAverageSmoother, SeasonalNaiveSmoother, TunedSmoother,
                        WeightedMovingAverageSmoother)
from .stats import detect_period
from .timeseries_analyzers import (AutocorrelationAnalyzer, CycleSummaryAnalyzer, DecompositionAnalyzer,
                                   DescriptiveAnalyzer, MannKendallAnalyzer, RegressionTrendAnalyzer,
                                   ResidualAnomalyAnalyzer, StationarityAnalyzer)

from .timeseries import MONTHS, month_label


def default_candidates(period, positive=True):
    """Return (name, smoother) pairs: single smoothers plus combinations.

    Tuned entries are re-fitted on each training window by the back-test, so the
    comparison never peeks at the data being forecast.
    """
    ema = lambda s: ExponentialSmoother.fit(s)
    holt = lambda s: DoubleExponentialSmoother.fit(s)
    hw_a = lambda s: HoltWintersSmoother.fit(s, period, "additive")
    hw_m = lambda s: HoltWintersSmoother.fit(s, period, "multiplicative")
    mode = "multiplicative" if positive else "additive"
    pairs = [("Seasonal naive (benchmark)", SeasonalNaiveSmoother(period)),
             ("MA(3)", MovingAverageSmoother(3)),
             (f"MA({period})", MovingAverageSmoother(period)),
             ("WMA(3)", WeightedMovingAverageSmoother(3)),
             ("EMA (tuned)", TunedSmoother(ema)),
             ("Holt (tuned)", TunedSmoother(holt)),
             ("Holt-Winters additive", TunedSmoother(hw_a))]
    if positive:
        pairs.append(("Holt-Winters multiplicative", TunedSmoother(hw_m)))
    pairs += [("Combo: MA(3) > EMA", ChainedSmoother([MovingAverageSmoother(3), ema])),
              ("Combo: EMA > Holt", ChainedSmoother([ema, holt])),
              ("Combo: Deseasonalized EMA", DeseasonalizedSmoother(ema, period, mode)),
              ("Combo: Deseasonalized Holt", DeseasonalizedSmoother(holt, period, mode)),
              ("Combo: Blend HW-add + Deseas. Holt",
               BlendedSmoother([hw_a, DeseasonalizedSmoother(holt, period, mode)]))]
    if positive:
        pairs.append(("Combo: Blend HW-add + HW-mult", BlendedSmoother([hw_a, hw_m])))
    return list(dict(pairs).items())


def _num(value, spec):
    """Format a number, or 'n/a' when it is undefined (for example CV of a zero mean)."""
    return "n/a" if value is None else format(value, spec)


def _findings(results, experiment):
    """Turn the analysis results into plain-language headline findings."""
    r = {x.label: x for x in results}
    d, reg, mk = r["Descriptive profile"].details, r["Regression trend"], r["Mann-Kendall"]
    dec, acf, st = r["Decomposition"].details, r["Autocorrelation"].details, r["Stationarity"]
    cyc, an = r["Cycle summary"].details, r["Residual anomalies"]
    rows = [["Level", f"mean {d['mean']:.1f}, median {d['median']:.1f}, SD {d['sd']:.1f} "
                      f"(CV {_num(d['cv_pct'], '.1f')}%), skewness {_num(d['skewness'], '+.2f')}"],
            ["Trend (regression)", f"{reg.value}; linear slope {reg.details['linear']['slope']:+.3f} per time unit "
                                   + (f"(R2 {reg.details['linear']['r2']:.3f}, p {format_p(reg.details['linear']['p'])})"
                                    if reg.details['linear']['p'] is not None else "(constant readings)")
                                   + (f"; growth {reg.details['growth_pct']:+.2f}% per time unit"
                                      if "growth_pct" in reg.details else "")],
            ["Trend (Mann-Kendall)", f"{mk.value}; Sen slope {list(mk.details['tests'].values())[-1]['sen_slope']:+.3f} per time unit"],
            ["Seasonality", f"period {dec['components']['period']}, {dec['model']} model, seasonal strength "
                            f"{dec['seasonal_strength']:.2f}, trend strength {dec['trend_strength']:.2f}"],
            ["Memory", f"lag-1 autocorrelation {acf['acf'][1]:.3f}; Ljung-Box p {format_p(acf['ljung_box'][1])}"],
            ["Stationarity", {"stationary": "Level ADF rejects a unit root at 5%",
                              "non-stationary": "Level ADF fails to reject a unit root at 5%",
                              "unavailable": "Level ADF unavailable"}[st.value]],
            ["Unusual points", f"{an.value} flagged after removing trend and seasonality"]]
    rows.insert(-3, ["Longer cycles", r["Cyclicity"].details["status"]])
    if cyc.get("cagr_pct") is not None:
        rows.insert(2, ["Cycle growth", f"{cyc['cagr_pct']:.2f}% compound growth per cycle"])
    if experiment.value:
        name, rmse, mape = experiment.details["ranking"][0]
        bench = experiment.details["benchmark_rmse"]
        rows.append(["Best smoother/forecaster", f"{name}: mean fold RMSE {rmse:.2f}, MAPE {mape_text(mape)}"
                     + (f", {100 * (1 - rmse / bench):.0f}% lower RMSE than seasonal naive" if bench else "")])
    if "test" in experiment.details:
        data = experiment.details
        rows.append(["Reserved test", f"RMSE {data['test']['rmse']:.2f} vs "
                     f"{data['baseline']['rmse']:.2f} for seasonal naive"])
    return Table("Key findings", ["Aspect", "Finding"], rows)


def _highlights(series, results, experiment, holdout):
    """Explain the fitted results without parsing formatted tables."""
    findings = {result.label: result for result in results}
    profile = findings["Descriptive profile"].details
    season = findings["Decomposition"].details["seasonal_strength"]
    lines = [
        f"Trend: {findings['Regression trend'].value}. Mean {profile['mean']:.2f}, "
        f"median {profile['median']:.2f}.",
        f"Seasonal strength: {season:.2f} on a scale from 0 to 1. "
        f"{findings['Cyclicity'].details['status']}.",
    ]
    anomalies = findings["Residual anomalies"]
    if anomalies.details["residual_mad"]:
        lines.append(f"Unusual readings after removing trend and seasonality: {anomalies.value}.")
    else:
        lines.append("Residual spread is zero by MAD, so unusual readings cannot be scored.")
    if experiment.value:
        lines.append(f"Selected {experiment.value} from {len(experiment.details['ranking'])} "
                                 "ranked methods by lowest average forecast RMSE.")
        if "test" in experiment.details:
            scores = experiment.details
            lines.append(
                f"Reserved test ({series.label(len(series)-holdout)} to {series.label(-1)}): "
                f"RMSE {scores['test']['rmse']:.2f} vs {scores['baseline']['rmse']:.2f} "
                "for repeating last season. Lower is better.")
        else:
            lines.append("All test windows contributed to selection. No separate final test.")
    else:
        lines.append("No method completed all available forecast windows.")
    return lines


def full_report(series, period=None, holdout=12, folds=3, season_names=None, title=None, future=0, reserve=False):
    """Build the complete tabular report for a series.

    Args:
        series: the TimeSeries to analyse.
        period: season length; detected from the data when omitted.
        holdout: forecast horizon of the smoother experiment.
        folds: rolling origins used by the experiment.
        season_names: optional names, inferred for consecutive calendar labels.
        title: report heading.
        reserve: set aside the last holdout block before selecting a forecast model.
        future: optional number of steps beyond the observed data.
    """
    detected = period is None
    _windows(holdout, folds)
    if type(future) is not int or future < 0:
        raise ValueError("future must be a nonnegative integer.")
    if reserve and detected:
        raise ValueError("Specify period in advance for reserved testing.")
    if detected:
        period = detect_period(series.values)
    elif type(period) is not int or period < 2:
        raise ValueError("period must be an integer of at least 2.")
    if period is None:
        raise ValueError("No seasonal period detected; pass period= (the report needs a repeating cycle).")
    if len(series) < 2 * period:
        raise ValueError(f"A period of {period} needs at least {2 * period} readings; "
                         f"the series has {len(series)}.")
    calendar = series.first_month()
    if season_names is None and period == 12 and calendar is not None:
        offset = calendar % 12
        season_names = MONTHS[offset:] + MONTHS[:offset]
    if reserve and holdout >= len(series):
        raise ValueError("Reserved testing needs a training history.")
    positive = min(series.values[:-holdout] if reserve else series.values) > 0
    pipeline = AnalysisPipeline(series, [
        DescriptiveAnalyzer(), CycleSummaryAnalyzer(period, season_names),
        RegressionTrendAnalyzer(period=period), MannKendallAnalyzer(period),
        AutocorrelationAnalyzer(period=period), DecompositionAnalyzer(period, "auto", season_names),
        StationarityAnalyzer(period), ResidualAnomalyAnalyzer(period), CyclicityAnalyzer(period)])
    results = pipeline.run()
    candidates = default_candidates(period, positive)
    if reserve:
        experiment = ForecastStudy(period, holdout, folds).run(series, candidates)
    else:
        experiment = compare_smoothers(series, candidates, holdout, folds,
                                       "Smoother experiment: single methods vs combinations")
    report = Report(title or "Time series descriptive analytics report", [
        f"Observations: {len(series)}  |  Span: {series.label(0)} to {series.label(len(series) - 1)}  |  "
        f"Step: {series.step:g}",
        f"Seasonal period: {period}" + (" (detected from the ACF)" if detected else "")])
    report.highlights = _highlights(series, results, experiment, holdout)
    report.add(_findings(results, experiment))
    for result in results:
        report.add(*result.tables)
    profiles = [("Moving average (3)", MovingAverageSmoother(3)),
                ("Weighted moving average (3)", WeightedMovingAverageSmoother(3)),
                ("Exponential (alpha 0.5)", ExponentialSmoother(0.5))]
    report.add(*compare_profiles(series, profiles, period).tables)
    report.add(*experiment.tables)
    if experiment.value:
        best = dict(candidates)[experiment.value]
        if not reserve:
            report.add(holdout_table(series, best, holdout, f"Last selection window: {experiment.value}"))
        try:
            fitted = best.smooth(series)
        except ValueError as error:
            if future:
                raise ValueError(f"Cannot refit {experiment.value} for future projections: {error}") from error
            report.meta.append(f"Final refit unavailable for {experiment.value}: {error}")
            return report
        report.add(smoothed_table(series, fitted, 12,
                                  f"Smoothed series of the best method: {experiment.value}"))
        if future:
            prediction = best.forecast(series, future)
            first = month_label(calendar + len(series)) if calendar is not None else str(prediction.index[0])
            report.highlights.append(f"Next estimate ({first}): {prediction[0]:.2f}. "
                                     f"Projected steps: {future}.")
            headers = ["Steps ahead", "Time index", "Forecast"]
            rows = [[i, t, v] for i, (t, v) in enumerate(zip(prediction.index, prediction), 1)]
            if calendar is not None:
                headers.append("Month")
                for j, row in enumerate(rows):
                    row.append(month_label(calendar + len(series) + j))
            report.add(Table("Future forecast", headers, rows,
                             f"{experiment.value} refitted on all observations. Point estimates only."))
    elif future:
        raise ValueError("No eligible forecaster. Reduce folds or holdout, or supply more observations.")
    return report
