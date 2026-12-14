# Trendlyzer

Trendlyzer compares forecasting methods for regularly spaced observations. The demo asks whether a model can predict monthly airline traffic more accurately than simply repeating last year's numbers. It uses 144 monthly observations from January 1949 through December 1960, in thousands of passengers.

**Demo result**  
Across 1957–1959, multiplicative Holt-Winters had the smallest mean annual RMSE among 14 methods. On the separately reserved year 1960, its RMSE was **16.88 thousand passengers**, compared with **50.71 thousand** for repeating the same month a year earlier. The earlier project version had already examined 1960. This is a reproducible retrospective evaluation. One test year cannot establish that the winner generalizes.

Python 3.10+ is required. Analysis, forecasts and visual reports use only the standard library.

## Try the demo

From the extracted project folder, run the following commands.

```sh
python demo.py
python -m unittest discover -s tests -v
```

Open `outputs/flights_report.html` in a browser. Tables 13–14 cover cycles and smoothing. Tables 15–17 select the model, 18–19 test it, and 21 projects 1961. Step 1 is January 1961. Each subsequent step is one month.

## Compare smoothers and investigate longer cycles

Open tables 13 and 14 in the demo. The yearly pattern is strong, but the exploratory screen finds no clear longer cycle. All three smoothers show growth across the same 142 months (March 1949 to December 1960). Exponential smoothing has the lowest sample SD of the three. A lower SD alone cannot tell you which model forecasts best.

```python
from trendlyzer import (TimeSeries, CyclicityAnalyzer, compare_profiles,
                        MovingAverageSmoother, WeightedMovingAverageSmoother,
                        ExponentialSmoother, StatisticsAnalyzer, TrendAnalyzer)

data = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
methods = [("Simple", MovingAverageSmoother(3)),
           ("Weighted", WeightedMovingAverageSmoother(3)),
           ("Exponential", ExponentialSmoother(0.5))]
print(compare_profiles(data, methods, period=12).tables[0].to_text())
columns = {"Mean": StatisticsAnalyzer(), "Direction": TrendAnalyzer()}
print(compare_profiles(data, methods, 12, columns).tables[0].to_text())
print(CyclicityAnalyzer(12).analyze(data).tables[0].to_text())
```

Each smoother processes the entire series before comparison on shared dates. The default table reports mean, median, sample SD, sample variance, range, slope per time unit, direction and residual anomaly count. A dash in the flags column indicates insufficient observations or zero residual MAD. The separate forecast ranking uses rolling windows.

The cycle screen averages over one season and removes a straight-line trend. It searches lags from two seasons to one third of the usable series (24–44 months here). The first local autocorrelation peak of at least 0.40 must also show an opposite swing at half the lag (correlation at most −0.20). These are adjustable-in-code heuristics without a significance guarantee. Irregular swings can be missed, and noise can produce peaks. The output is a candidate length in steps or None. Read details["status"] to distinguish limited history from a weak signal.

## Installation

Install this checkout with `python -m pip install .`. After the team publishes this version, the corresponding registry command is `python -m pip install trendlyzer==0.5.1`. Use the repository checkout for the sample data and demo. Installed users can supply their own CSV.

```sh
python -m trendlyzer data/flights.csv --value passengers --monthly year month --period 12 --reserve --future 12 --html report.html --out report.md --quiet
```

```python
from trendlyzer import TimeSeries, full_report

series = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
report = full_report(series, period=12, holdout=12, folds=3, future=12, reserve=True)
report.save_html("report.html", series)
print(report.tables[0].to_text())
```

Use `--future N` for N steps after the final reading. The best eligible model is fitted again on all observations. With the default zero, no future rows are produced. Use `--quiet` to skip terminal tables. The supplied flights data starts in January. For other 12-step cycles, supply your own ordered `season_names` to the Python API.

Command-line options: `--index COL` (numeric time column), `--period N` (detected from the ACF if omitted), `--holdout 12`, `--folds 3`, `--style grid|markdown`, `--out report.md`, `--csv-dir tables/` (one CSV per table).

`data/flights.csv` has the same columns as `seaborn.load_dataset("flights")` (year, month, passengers; 144 monthly rows). To rebuild it from seaborn: `sns.load_dataset("flights").to_csv("data/flights.csv", index=False)`. A complete sample report is in [`outputs/flights_report.txt`](../outputs/flights_report.txt) (also `.md` and one CSV per table in `outputs/tables/`).

## What the report contains

| Table | Method | How to read it |
| --- | --- | --- |
| Key findings | Plain-language summary of all results below | Start here. |
| Descriptive statistics | Mean, median, mode, trimmed / geometric / harmonic mean; SD, variance, range, IQR, MAD, CV; skewness, excess kurtosis; percentiles | Mean above median and positive skew mean a right tail. The mode is the exact most-frequent value, or the centre of the fullest Sturges histogram bin when nothing repeats. |
| Summary by cycle | Per-year (per-cycle) mean, median, SD, min, max, total, % change, compound growth | Shows level shift and growing volatility cycle by cycle. |
| Summary by season position | Per-month statistics and index vs overall mean (=100) | Shows the average seasonal shape. |
| Trend regression | OLS linear and log-linear fits with SE, t, p-value, R², 95% CI | Log-linear slope is a constant growth rate; compare prediction errors on the original scale because the response scales differ. |
| Mann-Kendall trend test | Non-parametric S, Z, p, Kendall tau-b, Sen slope; seasonal (Hirsch) version | Needs no normality; seasonal version compares the same season across cycles. |
| Autocorrelation function / diagnostics | ACF, PACF, 95% band, Ljung-Box Q, ACF-based period detection | Slow decay can suggest a trend. Repeated peaks can suggest seasonality. |
| Decomposition summary / seasonal indices | Classical additive or multiplicative (auto-chosen), trend and seasonal strength (Hyndman) | Strength near 1 means that component dominates. |
| Stationarity (ADF) | Augmented Dickey-Fuller on level, 1st, seasonal and seasonal+1st differences, AIC lag choice | Statistic below the critical value rejects the unit-root hypothesis at that threshold. |
| Residual anomalies | Robust modified z-score (MAD) on decomposition residuals | Ignores normal growth and peaks, unlike a raw z-score. |
| Smoother experiment | Rolling-origin back-test of 14 single and combined smoothers | See below. |
| Hold-out forecast / smoothed series | Actual vs forecast and observed vs smoothed for the best method | |

### Results on the flights data (all verified, see Testing)

- Mean 280.3, median 265.5, SD 120.0, skewness +0.58. Yearly means grow from 126.7 to 476.2 (12.8% compound growth per year); seasonal swings grow with the level, so the **multiplicative** model is selected automatically.
- Linear slope +2.66 thousand passengers/month (R² 0.854); log-linear growth +1.01% per month (R² 0.902). Mann-Kendall and seasonal Mann-Kendall both say *increasing*.
- Period 12 is detected automatically. July and August run about 25% above average, November about 20% below. Trend strength 0.99, seasonal strength 0.93.
- ADF on the level is 0.815. At 5%, the level test fails to reject a unit root and the seasonal difference test rejects it.
- Four points are flagged after removing trend and season (1951-Mar, 1952-Feb, 1953-Apr, 1960-Mar), each only just beyond the cutoff. The plain z-score flags none.

## The smoother experiment: single methods vs combinations

Smoothers (all in `smoothers.py`, all return a `TimeSeries`, most can also `forecast()`):

| Class | Idea |
| --- | --- |
| `MovingAverageSmoother`, `WeightedMovingAverageSmoother` | Trailing window average (running sums), optional weights. |
| `ExponentialSmoother` | Simple exponential smoothing; `.fit(series)` tunes alpha. |
| `DoubleExponentialSmoother` | Holt's linear trend (optionally damped); `.fit()` tunes alpha, beta. |
| `HoltWintersSmoother` | Level + trend + additive or multiplicative seasonality; `.fit()` tunes alpha, beta, gamma. |
| `SeasonalNaiveSmoother` | Benchmark: repeat last season. |
| `ChainedSmoother([a, b])` | **Combination:** output of one feeds the next (MA then exponential). |
| `BlendedSmoother([a, b], weights)` | **Combination:** weighted average of several smoothers. |
| `DeseasonalizedSmoother(base, period)` | **Combination:** remove seasonality, smooth, restore seasonality. |
| `TunedSmoother(factory)` | Re-fits parameters on whatever data it receives, so back-tests never peek at the test block. |

Parameter tuning uses a small bounded Nelder-Mead optimizer that minimizes one-step-ahead squared error. Combination parts may be a smoother or a callable such as `lambda s: ExponentialSmoother.fit(s)`.

`compare_smoothers()` back-tests every candidate over several rolling origins and reports Fit RMSE, Roughness, MAE, RMSE, MAPE, Bias and Skill versus the seasonal-naive benchmark. The flights study reserves the final year. Lower RMSE wins, while the other columns help explain tradeoffs.

| Rank | Method | Mean annual RMSE | Mean annual MAPE |
| --- | --- | ---: | ---: |
| 1 | Multiplicative Holt-Winters | 21.63 | 4.99% |
| 2 | Blend of both Holt-Winters methods | 21.65 | 4.86% |
| 3 | Additive Holt-Winters | 22.17 | 4.90% |
| 6 | Seasonal naive | 35.91 | 8.32% |
| 12 | Three-month moving average | 95.87 | 17.16% |

The top two models differ by just 0.02 thousand in mean annual RMSE. The blend has lower MAPE. In 1958 the benchmark outperformed the overall winner, with RMSE of 17.01 versus 30.49. In 1960 the winner overpredicted March by 43.73 thousand. A single average can hide such failures.

## Quick start in code

```python
from trendlyzer import (TimeSeries, AnalysisPipeline, DescriptiveAnalyzer, RegressionTrendAnalyzer,
                        DecompositionAnalyzer, ChainedSmoother, MovingAverageSmoother, DoubleExponentialSmoother)

flights = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
pipeline = AnalysisPipeline(
    flights,
    [DescriptiveAnalyzer(), RegressionTrendAnalyzer(period=12), DecompositionAnalyzer(12)],
    ChainedSmoother([MovingAverageSmoother(3), lambda s: DoubleExponentialSmoother.fit(s)]),
)
print(pipeline.report("My report"))          # tables; .results via pipeline.run()
```

The original API still works unchanged:

```python
from trendlyzer import (TimeSeries, AnalysisPipeline, StatisticsAnalyzer, TrendAnalyzer,
                        AnomalyAnalyzer, MovingAverageSmoother)

sales = TimeSeries([10, 12, 14, 16, 18], [1, 2, 3, 4, 5])
pipeline = AnalysisPipeline(sales, [StatisticsAnalyzer(), TrendAnalyzer(), AnomalyAnalyzer()], MovingAverageSmoother(3))
for result in pipeline.run():
    print(result.label, result.value)
```

```text
Mean 14
Trend upward
Anomalies 0
Smoothed (12.0, 14.0, 16.0)
```

(The moving average now uses running sums, so it prints floats; the values are equal to the old integers.)

Every analyzer returns an `AnalysisResult(label, value, details, tables)`. `value` is the headline, `details` holds raw numbers for other programs, and `tables` holds the report tables. Call `result.to_dict()` to reuse a result elsewhere, or `report.save_csv(folder)` to export tables.

## Reading the leaderboard

With `reserve=True`, choose the period in advance. The demo trains through December 1956, 1957 and 1958, forecasting the following year each time. Candidate eligibility uses the prefix available before 1960. Methods must complete all three windows. RMSE is computed separately in each window and averaged, so it differs from one pooled RMSE. MAPE omits zero actuals and all-zero folds. MAE and RMSE include zeros.

`ForecastStudy(12).run(series, candidates)` returns an AnalysisResult with the ranking, reserved metrics and window tables. The winning method is refitted through 1959 and tested on 1960. The 1961 projection then uses all 144 readings. No actuals for 1961 are provided. Descriptive statistics deliberately use the full history. Model selection never consumes those summaries.

For compatibility, `reserve=False` remains the default. Its last selection window is a diagnostic, so do not claim independent test performance. Reserved evaluation requires at least `period + holdout * (folds + 1)` readings. Some methods require more. Choose a fresh output folder for each CSV export.

Use `--monthly year month` for numeric months or English three-letter abbreviations. The monthly loader checks calendar order, including December to January. Generic `--labels` only supplies display text. With no numeric index, the generic loader assumes equally spaced rows.

## Limits and edge cases

The full report (`full_report()` and the command line) is built for a series with a repeating cycle:

- **It needs at least two full cycles.** A period of 12 needs 24 readings. Shorter data stops with a clear `ValueError`; the command line prints it as `trendlyzer: error: ...` and exits with code 2.
- **No repeating cycle found.** The message asks you to pass `period=` (or `--period`).
- **Constant series.** A flat response has no slope test. A perfect baseline has undefined skill. Zero residual MAD prevents reliable modified z-scores.
- **Zero or negative readings.** Multiplicative models require positive training data. If the reserved block introduces a zero, historical scores still stand, but refitting a multiplicative winner for future forecasts can fail.
- **Short training windows.** Holt-Winters needs two full seasons. When a back-test window is too short, that method is shown without a rank (`-`) and the others still run.
- **Time points must be evenly spaced and numeric** (day numbers, month numbers). Labels such as `1949-Jan` are for display only.

These cases are covered by `tests/test_edge_cases.py`, including a sweep over 7 shapes of data, 6 lengths and 4 periods.

## Where to start reading the code

1. `timeseries.py` (the `TimeSeries` container) and `pipeline.py` (how analyzers and smoothers are run).
2. `analyzers.py` and `smoothers.py` (small, original classes that show inheritance and polymorphism).
3. `timeseries_analyzers.py`, which uses `stats.py` for the calculations (each analyzer is short; the maths lives in `stats.py` and `decomposition.py`).
4. `report.py` (tables), then `evaluation.py` and `workflow.py` (the experiment and the full report).
5. `special.py` and `optimize.py` last: they support the p-values and the parameter tuning.

## OOP walkthrough

| Concept | Where to demonstrate it |
| --- | --- |
| Classes | Load a TimeSeries, run an AnalysisPipeline and export a Report. |
| Encapsulation | TimeSeries copies readings into a protected tuple and exposes read-only properties. |
| Inheritance | DescriptiveAnalyzer and MannKendallAnalyzer inherit from BaseAnalyzer. |
| Polymorphism | The same pipeline calls analyze(series) on each subclass, which computes a different result. |
| Dunder methods | len(series), series[0], iteration and equality use __len__, __getitem__, __iter__ and __eq__. |
| Composition | AnalysisPipeline holds a series, several analyzers and an optional smoother. Report contains Table objects. |

## Modules and class design

| Module | Contents |
| --- | --- |
| cleaning.py | Read CSV rows, validate numeric fields and normalize consecutive months. |
| visualization.py | Render the HTML dashboard and standalone SVG charts. |
| dashboard.py | Preserve the previous chart and dashboard imports. |
| utils.py | Check finite numbers and convert month labels. |
| timeseries.py | `TimeSeries`: validated immutable readings, regular index, optional labels, `from_csv`, `slice`. |
| stats.py | Descriptive statistics, ACF/PACF, Ljung-Box, OLS, Mann-Kendall, ADF, period detection. |
| special.py | Normal, t, beta and chi-square distribution functions for p-values. |
| decomposition.py | Centered moving average, seasonal indices, classical decomposition, strengths. |
| optimize.py | Bounded Nelder-Mead used for tuning. |
| smoothers.py | `BaseSmoother` and all smoothers and combinations above. |
| analyzers.py | Original `BaseAnalyzer`, `StatisticsAnalyzer`, `TrendAnalyzer`, `AnomalyAnalyzer`. |
| timeseries_analyzers.py | `DescriptiveAnalyzer`, `CycleSummaryAnalyzer`, `RegressionTrendAnalyzer`, `MannKendallAnalyzer`, `AutocorrelationAnalyzer`, `DecompositionAnalyzer`, `StationarityAnalyzer`, `ResidualAnomalyAnalyzer`. |
| pipeline.py | `AnalysisPipeline` (`run`, `summary`, `report`) and `AnalysisResult`. |
| validation.py | ForecastStudy, chronological model selection and reserved scoring |
| profiles.py | `compare_profiles` and `CyclicityAnalyzer` |
| evaluation.py | `compare_smoothers`, `backtest`, `holdout_table`, `forecast_errors`. |
| report.py | `Table` and `Report` (grid, Markdown, CSV and HTML output). |
| workflow.py, \_\_main\_\_.py | `full_report()` and the command line. |

```mermaid
classDiagram
    BaseSmoother <|-- MovingAverageSmoother
    BaseSmoother <|-- WeightedMovingAverageSmoother
    BaseSmoother <|-- ExponentialSmoother
    BaseSmoother <|-- DoubleExponentialSmoother
    BaseSmoother <|-- HoltWintersSmoother
    BaseSmoother <|-- SeasonalNaiveSmoother
    BaseSmoother <|-- TunedSmoother
    BaseSmoother <|-- ChainedSmoother
    BaseSmoother <|-- BlendedSmoother
    BaseSmoother <|-- DeseasonalizedSmoother
    ChainedSmoother o-- BaseSmoother
    BlendedSmoother o-- BaseSmoother
    DeseasonalizedSmoother o-- BaseSmoother
    BaseAnalyzer <|-- StatisticsAnalyzer
    BaseAnalyzer <|-- TrendAnalyzer
    BaseAnalyzer <|-- AnomalyAnalyzer
    BaseAnalyzer <|-- DescriptiveAnalyzer
    BaseAnalyzer <|-- CyclicityAnalyzer
    BaseAnalyzer <|-- CycleSummaryAnalyzer
    BaseAnalyzer <|-- RegressionTrendAnalyzer
    BaseAnalyzer <|-- MannKendallAnalyzer
    BaseAnalyzer <|-- AutocorrelationAnalyzer
    BaseAnalyzer <|-- DecompositionAnalyzer
    BaseAnalyzer <|-- StationarityAnalyzer
    BaseAnalyzer <|-- ResidualAnomalyAnalyzer
    ForecastStudy ..> BaseSmoother
    ForecastStudy ..> AnalysisResult
    AnalysisPipeline o-- TimeSeries
    AnalysisPipeline o-- BaseAnalyzer
    AnalysisPipeline o-- BaseSmoother
    AnalysisPipeline ..> AnalysisResult
    AnalysisResult o-- Table
    Report o-- Table
```

## Testing and validation

`python -m unittest discover -s tests -v` runs the full suite. The statistics were cross-checked against NumPy and SciPy (mean, quantiles, trimmed/geometric/harmonic means, skewness, kurtosis, ACF, PACF, regression with SE and CI, t and chi-square p-values, Kendall tau-b, Theil-Sen slope) and against published results for this dataset: R's `decompose()` seasonal indices (multiplicative January 0.9102, February 0.8836) and the statsmodels ADF result (statistic 0.8154, 13 lags, 130 observations). Holt, Holt-Winters, chains, blends and deseasonalizing are tested against series whose exact forecast is known.

## Interpretation notes and limits

- **Moving average.** Each complete window is labeled by its final time point. A window larger than the series raises ValueError.
- **Exponential smoothing.** The first output equals the first reading. Valid alpha values are greater than zero and at most one.
- **Original trend and anomaly analyzers.** Unchanged: least-squares slope with a stable band (default ±0.1), and population z-scores above 3. A population z-score cannot exceed sqrt(n − 1), so short series may never flag anything (see `detectable`).
- **Regular spacing required.** Readings must be evenly spaced and in time order; the CSV loader does not sort or fill gaps.
- **ADF critical values** are the asymptotic MacKinnon values (-3.43, -2.86, -2.57 for constant-only), not finite-sample ones, and no p-value is reported.
- **Classical decomposition** loses period/2 points at each end and assumes a fixed seasonal pattern. Modified-z anomaly scoring therefore covers 132 of 144 flights points.
- **Holt-Winters start-up** values are heuristic (first two seasons); they are exact for additive data and approximate for multiplicative data with a trend. Parameters come from Nelder-Mead and may be a local optimum.
- **Mann-Kendall** is O(n²) in the series length, which is fine for hundreds or a few thousand points.

## Project team

Group 7:

Bautista, Advincula, Sumoroy, Ranara and Apidol.

## License

MIT. See [LICENSE](../LICENSE).
