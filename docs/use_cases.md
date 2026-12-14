# Six ways to use Trendlyzer

Run the examples from the repository root after installation. Each block includes its own imports.

## 1. Summarize a short series

A shop has five days of sales. It can inspect the mean and trend before it has enough data for seasonal forecasting.

```python
from trendlyzer import TimeSeries, AnalysisPipeline, StatisticsAnalyzer, TrendAnalyzer

sales = TimeSeries([10, 12, 14, 16, 18], range(5))
results = AnalysisPipeline(sales, [StatisticsAnalyzer(), TrendAnalyzer()]).run()
print([r.value for r in results])  # [14.0, 'upward']
```

## 2. Compare smoothing methods

The three methods start on different dates. The comparison uses only dates shared by every output.

```python
from trendlyzer import (TimeSeries, MovingAverageSmoother, WeightedMovingAverageSmoother,
                        ExponentialSmoother, compare_profiles)

s = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
methods = [("Simple", MovingAverageSmoother(3)), ("Weighted", WeightedMovingAverageSmoother(3)),
           ("Exponential", ExponentialSmoother(0.5))]
print(compare_profiles(s, methods, period=12).tables[0].to_text())
```

## 3. Find months worth reviewing

The analyzer removes estimated trend and seasonality. A flagged observation deserves investigation before anyone changes the data.

```python
from trendlyzer import TimeSeries, ResidualAnomalyAnalyzer

s = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
r = ResidualAnomalyAnalyzer(12).analyze(s)
print([flag["time"] for flag in r.details["flags"]])
```

## 4. Check for a longer cycle

The screen looks for repeated movements beyond the annual pattern. A weak signal cannot prove a cycle is absent.

```python
from trendlyzer import TimeSeries, CyclicityAnalyzer

s = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
print(CyclicityAnalyzer(12).analyze(s).details["status"])
```

## 5. Test two seasonal forecasts

Each earlier window tunes the model again. The last year stays outside the ranking.

```python
from trendlyzer import TimeSeries, ForecastStudy, SeasonalNaiveSmoother, HoltWintersSmoother, TunedSmoother

s = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
methods = [("Last year", SeasonalNaiveSmoother(12)),
           ("Holt-Winters", TunedSmoother(lambda past: HoltWintersSmoother.fit(past, 12, "multiplicative")))]
study = ForecastStudy(12).run(s, methods)
print(study.value, round(study.details["test"]["rmse"], 2))
```

## 6. Export a report for a meeting

The dashboard and SVG images work offline. The CSV tables preserve the numerical results for a spreadsheet.

```python
from trendlyzer import TimeSeries, full_report

s = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
report = full_report(s, period=12, reserve=True, future=12)
report.save_charts("meeting", s)
report.save_html("meeting/report.html", s)
report.save_csv("meeting/tables")
```
