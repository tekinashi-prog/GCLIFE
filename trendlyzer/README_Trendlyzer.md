# Trendlyzer

**GitHub:** https://github.com/tekinashi-prog/GCLIFE

A lightweight Python library for **descriptive time-series analysis**. Trendlyzer reads regularly spaced data, calculates descriptive statistics, identifies trends and seasonal patterns, checks stationarity, flags unusual observations, and compares three smoothing methods over the same dates. It also generates report-ready CSV tables, an HTML report, and an SVG chart.

Requires **Python 3.10 or newer**. The library has no third-party runtime dependencies.

## Installation

Clone or download this repository, then open a terminal in the project folder and run:

```bash
python -m pip install .
```

To install the optional development tools for building and checking a package:

```bash
python -m pip install build twine
```

## What it does

- **Loads time-series data:** reads CSV files and stores observations with their matching time points and labels.
- **Validates monthly data:** checks that months are valid, consecutive, and not missing, repeated, or reversed.
- **Descriptive statistics:** calculates count, mean, median, sample standard deviation, variance, minimum, maximum, range, skewness, and excess kurtosis.
- **Trend analysis:** calculates the fitted slope and classifies the direction as upward, downward, or stable.
- **Seasonal patterns:** performs additive or multiplicative decomposition, measures seasonal strength, and screens for possible longer cycles.
- **Stationarity checks:** compares the original series with first differences and seasonal differences using an Augmented Dickey-Fuller test.
- **Anomaly detection:** uses seasonal residuals and the median absolute deviation to flag unusual observations for review.
- **Smoother comparison:** compares moving average, weighted moving average, and exponential smoothing over the same dates.
- **Report generation:** exports five CSV tables, a standalone HTML report, and an SVG chart.

## Quick start

```python
from trendlyzer import TimeSeries, AnalysisPipeline

# 1. Load the monthly flights data
series = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")

# 2. Create and run the analysis pipeline
pipeline = AnalysisPipeline(series, period=12)
results = pipeline.run()

# 3. View a short summary and compare smoothing methods
print(pipeline.summary())
print(pipeline.compare())

# 4. Save a chart and report files
pipeline.plot("outputs/trend.svg")
pipeline.report("outputs", "Monthly airline passengers (thousands)")
```

Run the included example from the project folder:

```bash
python demo.py
```

The demo loads the sample CSV, prints the summary and smoother comparison, and updates the files in `outputs/`.

## How to prepare the time-series CSV

The included `data/flights.csv` uses three columns:

| year | month | passengers |
|---|---|---:|
| 1949 | Jan | 112 |
| 1949 | Feb | 118 |
| 1949 | Mar | 132 |
| 1949 | Apr | 129 |

- **`year` and `month`** identify each monthly observation.
- **`passengers`** contains the numeric value to analyze (in thousands in this example).
- Monthly rows must be in chronological order with no missing or repeated months.
- Month values can use English abbreviations such as `Jan` or numbers from `1` to `12`.
- For other regularly spaced data, use `TimeSeries.from_csv("sales.csv", "sales", index_column="week")`.
- If no index column is supplied to `from_csv()`, the loader uses row order. It cannot identify calendar gaps in that case.

Choose a `period` based on the number of observations in one seasonal cycle. For monthly data with a yearly pattern, use `period=12`. Seasonal decomposition requires at least two complete periods. The default smoother comparison also needs at least two shared dates after smoothing.

## Sample outputs

The example uses the seaborn flights dataset supplied in `data/flights.csv`. It contains **144 monthly observations**.

Running `python demo.py` produces a summary similar to:

```text
144 observations | Mean 280.30 | Trend upward | Flags 4
Moving average (3)             mean 280.50 | upward | flags 0
Weighted moving average (3)    mean 281.19 | upward | flags 1
Exponential (0.5)              mean 280.34 | upward | flags 0
```

The original series has an upward fitted trend of about **2.66 thousand passengers per month**. The three smoothers retain the upward direction on their shared dates. The number of flagged observations differs by method, so a lower flag count alone does not mean a smoother is better.

**Comparison of the original series and the three smoothing methods**

![Trendlyzer smoothing comparison](outputs/trend.svg)

**Report files**

- [report.html](outputs/report.html) — standalone report with the chart and all five analysis tables.
- [01_statistics.csv](outputs/01_statistics.csv) — descriptive statistics for the original series.
- [02_patterns.csv](outputs/02_patterns.csv) — trend slope, trend direction, seasonal strength, decomposition model, and longer-cycle screening.
- [03_stationarity.csv](outputs/03_stationarity.csv) — ADF results for the original, differenced, and seasonally differenced series.
- [04_anomalies.csv](outputs/04_anomalies.csv) — observations flagged by their seasonal residual scores.
- [05_comparison.csv](outputs/05_comparison.csv) — statistics, trend, and flag counts for each smoother over shared dates.
- [trend.svg](outputs/trend.svg) — chart comparing the original readings with the smoothed series.

## Use cases

1. **Summarizing a time series:** describe its center, spread, and distribution using descriptive statistics.
2. **Identifying trend direction:** measure whether readings generally increase, decrease, or remain stable.
3. **Examining seasonality:** estimate seasonal effects and seasonal strength using a selected period.
4. **Checking stationarity:** compare the original data with first and seasonal differences.
5. **Reviewing unusual observations:** flag possible anomalies after accounting for trend and seasonality.
6. **Comparing smoothing methods:** inspect how moving average, weighted moving average, and exponential smoothing affect the same series.

See [docs/guide.md](docs/guide.md) for explanations of the methods and examples.

## Class diagram

The class diagram shows how `AnalysisPipeline`, `TimeSeries`, the analyzer classes, and the smoother classes relate to one another.

![Trendlyzer class diagram](docs/classes.png)

The editable Graphviz source is available in [docs/classes.dot](docs/classes.dot).

## Sequence diagram

The sequence diagram shows the workflow from loading the monthly CSV to smoothing the data, running the analyses, aligning dates, and exporting the report.

See [docs/sequence.md](docs/sequence.md).

## OOP concepts used

| Concept | Where |
|---|---|
| Encapsulation | `TimeSeries` validates its input and exposes its values, time index, and labels through read-only properties. |
| Abstraction | `BaseAnalyzer` defines the `analyze()` interface, while `BaseSmoother` defines the `smooth()` interface. |
| Inheritance | The five analyzer classes inherit from `BaseAnalyzer`. `MovingAverageSmoother` and `ExponentialSmoother` inherit from `BaseSmoother`; `WeightedMovingAverageSmoother` extends `MovingAverageSmoother`. |
| Polymorphism | The pipeline runs different analyzers through `analyze()` and different smoothing methods through `smooth()`. |
| Composition | `AnalysisPipeline` contains a time series, a collection of analyzers, and a collection of smoothers. |
| Dunder methods | `TimeSeries` implements `__len__`, `__getitem__`, `__iter__`, `__eq__`, `__hash__`, and `__repr__`. |
| Class methods | `TimeSeries.from_csv()` and `TimeSeries.from_monthly_csv()` provide named ways to construct a series from CSV data. |

## Running the demo and the tests

```bash
python demo.py
python -m unittest discover -s tests -v
```

The tests cover the core pipeline, statistical calculations, CSV loading and validation, smoothing methods, analysis results, and report exports.

The current project archive was checked with the command above: **29 tests passed**.

## Project structure

```text
GCLIFE/
├── trendlyzer/
│   ├── __init__.py       # Public imports and package version
│   ├── cleaning.py       # TimeSeries, CSV loading and validation
│   ├── utils.py          # Shared input validation
│   ├── stats.py          # Statistics, decomposition and ADF calculations
│   ├── smoothers.py      # Moving, weighted and exponential smoothers
│   ├── analyzers.py      # Statistics, trend, pattern, stationarity and anomaly analysis
│   ├── pipeline.py       # Coordinates analysis and smoother comparison
│   └── visualization.py  # CSV, HTML and SVG report generation
├── tests/
│   ├── test_core.py
│   ├── test_stats.py
│   └── test_timeseries.py
├── data/
│   └── flights.csv       # Monthly airline passenger dataset
├── docs/
│   ├── classes.dot       # Class diagram source
│   ├── classes.png       # Class diagram
│   ├── guide.md          # Methods and OOP guide
│   └── sequence.md       # Analysis workflow
├── outputs/
│   ├── 01_statistics.csv
│   ├── 02_patterns.csv
│   ├── 03_stationarity.csv
│   ├── 04_anomalies.csv
│   ├── 05_comparison.csv
│   ├── report.html
│   └── trend.svg
├── demo.py
├── setup.py
├── pyproject.toml
├── requirements.txt
├── MANIFEST.in
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Contributors

| Member | Main responsibilities | Assigned files |
|---|---|---:|
| Advincula | Data cleaning, shared utilities, and sample dataset | 3 |
| Ranara | Statistical calculations and smoothing methods | 2 |
| Apidol | Analysis classes and visualization/report generation | 2 |
| Bautista | Analysis pipeline, package setup, and repository workflow files | 6 |
| Sumoroy | Tests, demo, documentation, sample outputs, and project README | 21 |

The file assignments are listed below for reference.

| Member | Assigned files |
|---|---|
| Advincula | `trendlyzer/cleaning.py`, `trendlyzer/utils.py`, `data/flights.csv` |
| Ranara | `trendlyzer/stats.py`, `trendlyzer/smoothers.py` |
| Apidol | `trendlyzer/analyzers.py`, `trendlyzer/visualization.py` |
| Bautista | `trendlyzer/pipeline.py`, `trendlyzer/__init__.py`, `.github/workflows/test.yml`, `.github/pull_request_template.md`, `.gitignore`, `CONTRIBUTING.md` |
| Sumoroy | `tests/test_core.py`, `tests/test_stats.py`, `tests/test_timeseries.py`, `demo.py`, `README.md`, `LICENSE`, `setup.py`, `pyproject.toml`, `MANIFEST.in`, `requirements.txt`, `docs/classes.dot`, `docs/classes.png`, `docs/guide.md`, `docs/sequence.md`, `outputs/01_statistics.csv`, `outputs/02_patterns.csv`, `outputs/03_stationarity.csv`, `outputs/04_anomalies.csv`, `outputs/05_comparison.csv`, `outputs/report.html`, `outputs/trend.svg` |

## License

MIT License. See [LICENSE](LICENSE).
