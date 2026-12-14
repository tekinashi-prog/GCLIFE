# Trendlyzer

[GitHub repository](https://github.com/tekinashi-prog/GCLIFE) · [Sample report](outputs/flights_report.md) · [Use cases](docs/use_cases.md) · [Analysis guide](docs/analysis-guide.md)

Trendlyzer is a Python library for analyzing regularly spaced observations. It checks dates, summarizes trends, compares smoothing methods and tests forecasts against a simple benchmark.

**Can a model predict airline traffic better than repeating last year's numbers?** In the sample study, multiplicative Holt-Winters reduced the 1960 forecast error (RMSE) from 50.71 to 16.88 thousand passengers. The model still missed March by about 44 thousand passengers.

## Installation

Use Python 3.10 or later. From the extracted repository folder, run the following command.

```bash
python -m pip install .
```

The library uses only the Python standard library at runtime. This is a local release candidate. The team has yet to verify a public PyPI installation.

## What it does

- **Checks the input.** Catch missing months, duplicates and nonnumeric readings before analysis.
- **Describes the series.** Calculate the mean, median, spread, trend and changes across years.
- **Examines patterns.** Separate seasonal effects from longer swings and flag unusual residuals.
- **Compares smoothers.** Evaluate three methods on the same dates using eight measurements.
- **Tests forecasts.** Rank 14 methods on earlier years and compare the winner with a seasonal baseline on a reserved year.
- **Exports results.** Save a standalone HTML report, text, Markdown, CSV tables and scalable SVG charts.

## Quick start

```python
from trendlyzer import TimeSeries, full_report

flights = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
print(len(flights))  # 144 monthly readings

report = full_report(flights, period=12, reserve=True, future=12,
                     title="Monthly airline passengers (thousands)")
print(report.tables[0].to_text())
report.save_html("report.html", flights)
report.save_charts("charts", flights)
report.save_csv("tables")
```

The seasonal period is 12 months. The study sets aside the final 12 observations before ranking models. It then uses all 144 observations to project the following 12 months.

## Prepare your CSV

Export a spreadsheet as CSV with one row per month in chronological order. The first three rows of [flights.csv](data/flights.csv) look like this.

| year | month | passengers |
| ---: | :--- | ---: |
| 1949 | Jan | 112 |
| 1949 | Feb | 118 |
| 1949 | Mar | 132 |

Use numeric months from 1 to 12 or three-letter English abbreviations. To analyze sales, replace `passengers` with your numeric column name in the CSV and code. The default reserved study needs at least 60 months. Some candidates need longer histories. For shorter or nonseasonal data, try the [basic pipeline](docs/use_cases.md#1-summarize-a-short-series).

## Sample outputs

### Passenger traffic and the 1961 projection

The seasonal peaks rise over time. Observations end in December 1960. The orange portion shows estimates for 1961, for which this dataset has no actual readings.

![Monthly airline passenger counts and 12 forecast months](outputs/history.svg)

### The 1960 forecast against actual passenger counts

The seasonal benchmark repeats 1959. The selected model tracks the summer peaks more closely, but overestimates March and August. All counts are in thousands.

![Actual readings, Holt-Winters predictions and a seasonal baseline during 1960](outputs/reserved-test.svg)

| Method | MAE | RMSE | MAPE |
| --- | ---: | ---: | ---: |
| Multiplicative Holt-Winters | 11.61 | 16.88 | 2.45% |
| Seasonal naive | 47.83 | 50.71 | 9.99% |

RMSE gives larger misses more weight. The comparison covers a single reserved year. The previous release had already explored this dataset, so treat this as a retrospective example.

### Three smoothers on the same 142 months

| Smoother | Mean | Sample SD | Trend | Flags |
| --- | ---: | ---: | --- | ---: |
| Moving average | 280.50 | 116.94 | Upward | 0 |
| Weighted moving average | 281.19 | 117.19 | Upward | 1 |
| Exponential | 280.34 | 115.50 | Upward | 0 |

A smoother can hide an unusual observation. Use the [full comparison](outputs/tables/14_analyzer_results_by_smoother.csv) to examine the eight measurements and the [forecast results](outputs/tables/18_reserved_test_results.csv) to judge predictive accuracy.

- [Read the full Markdown report](outputs/flights_report.md) or [plain text report](outputs/flights_report.txt).
- [Download the HTML dashboard](outputs/flights_report.html) and open it locally.
- [Browse all 21 CSV tables](outputs/tables) or [check the 1961 projections](outputs/tables/21_future_forecast.csv).

## Use cases

[Six runnable examples](docs/use_cases.md) show how to summarize short data, compare smoothers, inspect residual anomalies, check longer cycles, test a forecast and export a monthly report.

## Class diagram

The pipeline holds a series and calls each analyzer. ForecastStudy separately evaluates competing smoothers. Hollow triangles point to parent classes. Diamonds mark objects held by the pipeline.

![Selected Trendlyzer classes and their relationships](docs/classes.png)

[Full class hierarchy](docs/analysis-guide.md#modules-and-class-design) · [Editable diagram source](docs/classes.dot)

## Sequence diagram

```mermaid
sequenceDiagram
    participant D as Demo
    participant T as TimeSeries
    participant R as full_report
    participant F as ForecastStudy
    participant M as Smoothers
    D->>T: Load monthly CSV
    T-->>D: Validated series
    D->>R: Set period and reserve final year
    R->>F: Run forecast study
    loop Each earlier window
        F->>M: Fit on past observations
        M-->>F: Predict the next year
    end
    F->>M: Forecast reserved year with winner and baseline
    M-->>F: Predictions
    F-->>R: Ranking and test errors
    R->>M: Refit winner using full history
    M-->>R: Future estimates
    R-->>D: Report ready for export
```

[Step-by-step walkthrough](docs/sequence_diagram.md) · [Plain text](docs/sequence_diagram.txt)

## OOP concepts

| Concept | Example in Trendlyzer |
| --- | --- |
| Classes | TimeSeries, AnalysisPipeline, ForecastStudy and Report each handle a different task. |
| Encapsulation | TimeSeries stores protected tuples and exposes read-only properties. |
| Inheritance | DescriptiveAnalyzer and CyclicityAnalyzer inherit from BaseAnalyzer. |
| Polymorphism | The pipeline calls analyze on each subclass and each supplies its own calculation. |
| Composition | Report contains Table objects. The pipeline combines data, analyzers and an optional smoother. |
| Dunder methods | TimeSeries implements `__len__`, `__iter__`, `__getitem__`, `__eq__`, `__hash__` and `__repr__`. |

## Run the demo and tests

```bash
python demo.py
python -m unittest discover -s tests -v
```

The demo regenerates [outputs](outputs). In a notebook opened at the project root, use `%run demo.py`. For a shorter command-line run, use the following example.

```bash
python -m trendlyzer data/flights.csv --value passengers --monthly year month --period 12 --reserve --future 12 --html report.html --quiet
```

## Project structure

| Path | Contents |
| --- | --- |
| [trendlyzer](trendlyzer) | Reusable library, mathematical functions, report writers and command-line interface |
| [data](data) | Sample monthly passenger records |
| [demo.py](demo.py) | End-to-end demonstration and custom pipeline |
| [docs](docs) | Use cases, class and sequence diagrams, formulas and limitations |
| [outputs](outputs) | Charts, reports and CSV tables produced by the demo |
| [tests](tests) | Unit and integration tests |
| [pyproject.toml](pyproject.toml) | Package metadata, version source and installation settings |

## Sample data

The included flights dataset contains 144 monthly observations from January 1949 through December 1960. Each unit represents a thousand airline passengers. It follows the year, month and passengers format of the seaborn flights dataset. Running the demo requires no network connection.

## Contributors

**Group 7** members and their assigned responsibilities are listed below.

| Member | Role | Module and Assigned Classes |
| --- | --- | --- |
| **Bautista, Michael** | Group Leader, Developer | `pipeline.py`, `report.py`, `evaluation.py`, `workflow.py`, `main.py`, and `__init__.py`.  |
| **Advincula, Kathleen** | Developer | `timeseries.py`: `TimeSeries` and its dunder methods, including CSV loading and period labels. `tests/`: `test_timeseries.py` and `test_trendlyzer.py`. |
| **Ranara, Hermae** | Developer | `smoothers.py`: Moving average, weighted moving average, exponential, double exponential, Holt-Winters, seasonal naive, chained, blended, deseasonalized, and tuned smoothers. `optimize.py`: Parameter tuning. `tests/`: `test_smoothers_ts.py`. |
| **Apidol, John** | Developer | `analyzers.py` and `timeseries_analyzers.py`: Statistical, descriptive, trend, anomaly, cyclicity, autocorrelation, decomposition, and stationarity analyzers. `stats.py`, `special.py`, and `decomposition.py`: Statistical calculations. `tests/`: `test_stats.py` and `test_analyzers.py`. |
| **Sumoroy, Harry** | Testing and Documentation | `tests/`: Edge-case and time-series analyzer tests. Maintains `README.md`, `CHANGES.md`, `LICENSE`, `setup.py`, `pyproject.toml`, `.gitignore`, `demo.py`, sample data, and examples. Handles TestPyPI and PyPI release. |

See [UPDATED Roles and Responsibilities](https://github.com/tekinashi-prog/GCLIFE) for the project's role assignments and [CONTRIBUTING.md](CONTRIBUTING.md) for the review process.

## License

[MIT License](LICENSE)
