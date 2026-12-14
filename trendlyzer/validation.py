"""Separate model selection from assessment on the final chronological block."""
from .evaluation import _windows, compare_smoothers, forecast_errors
from .pipeline import AnalysisResult
from .report import Table
from .smoothers import SeasonalNaiveSmoother


class ForecastStudy:
    """Choose a model using rolling windows, then score a reserved time block."""

    def __init__(self, period, holdout=12, folds=3):
        """Fix the season length, forecast horizon and number of selection windows."""
        _windows(holdout, folds)
        if type(period) is not int or period < 2:
            raise ValueError("Specify a fixed season length of at least two steps.")
        self._period, self._holdout, self._folds = period, holdout, folds

    def run(self, series, candidates):
        """Rank named methods on the prefix and evaluate the winner against last season.

        Supply fresh smoothers or training-only factories wrapped in TunedSmoother.
        The last holdout observations do not enter the ranking.
        """
        h, folds = self._holdout, self._folds
        required = (folds + 1) * h + self._period
        if len(series) < required:
            raise ValueError(f"Reserved testing needs at least {required} readings. "
                             "Reduce folds or holdout, or provide more data.")
        train, test = series.slice(0, -h), series.slice(-h)
        methods = list(candidates)
        ranking = compare_smoothers(train, methods, h, folds, "Model selection on earlier windows")
        if ranking.value is None:
            raise ValueError("No method completed every selection window.")
        best = dict(methods)[ranking.value]
        baseline = SeasonalNaiveSmoother(self._period)
        windows = []
        for k in range(folds, 0, -1):
            start = len(train) - k * h
            past, actual = train.slice(0, start), train.values[start:start+h]
            errors = [forecast_errors(actual, method.forecast(past, h).values)["rmse"]
                      for method in (best, baseline)]
            windows.append([past.label(-1), train.label(start), train.label(start+h-1), *errors])
        prediction = best.forecast(train, h)
        naive = baseline.forecast(train, h)
        scores = forecast_errors(test.values, prediction.values)
        reference = forecast_errors(test.values, naive.values)
        skill = 1 - scores["rmse"] / reference["rmse"] if reference["rmse"] else None
        summary = Table("Reserved test results", ["Method", "MAE", "RMSE", "MAPE %", "Bias"],
                        [[label, metrics["mae"], metrics["rmse"], metrics["mape"], metrics["bias"]]
                         for label, metrics in [(ranking.value, scores), ("Seasonal naive", reference)]],
                        f"Selected through {train.label(-1)}. Tested on {test.label(0)} to {test.label(-1)}. "
                        "Positive bias means overprediction. MAPE excludes zero actuals.")
        comparison = Table("Forecasts on reserved dates", ["Date", "Observed", "Selected", "Seasonal naive", "Error"],
                           [[test.label(i), a, f, n, f-a] for i, (a, f, n) in enumerate(zip(test, prediction, naive))],
                           "Error equals the selected forecast minus the observation.")
        schedule = Table("Selection windows", ["Train through", "Start", "End", "Selected RMSE", "Naive RMSE"],
                         windows, f"Each forecast uses only earlier readings. Selected method: {ranking.value}.")
        return AnalysisResult("Reserved forecast study", ranking.value,
                              dict(ranking.details, test=scores, baseline=reference, skill=skill),
                              [*ranking.tables, schedule, summary, comparison])
