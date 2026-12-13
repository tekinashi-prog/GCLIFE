# Trendlyzer

**A Python Library for Time-Series Descriptive Analytics and Smoothing**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Version 0.2.0](https://img.shields.io/badge/version-0.2.0-orange.svg)](https://github.com/tekinashi-prog/GCLIFE)
[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests: 78 passed](https://img.shields.io/badge/tests-78%20passed-brightgreen.svg)](#testing-and-validation)

Trendlyzer is a lightweight Python library for analyzing time-series data recorded at regular intervals. It provides tools for descriptive statistics, trend analysis, seasonality detection, autocorrelation, stationarity testing, anomaly detection, and smoothing.

It also supports combined smoothing methods, rolling-origin back-testing, hold-out forecast evaluation, and tabular report generation in text, Markdown, and CSV formats.

**Requires Python 3.10 or later.** Runtime calculations use Python's standard library and do not require external numerical or data-analysis packages such as NumPy, pandas, SciPy, or statsmodels.

## Installation

Clone the repository and enter the project directory:

```bash
git clone https://github.com/tekinashi-prog/GCLIFE.git
cd GCLIFE
```

Create and activate a virtual environment.

**Windows:**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the package:

```bash
python -m pip install .
```

## Quick Start

Load a dataset, select analyzers, and create an analysis pipeline:

```python
from trendlyzer import (
    TimeSeries,
    AnalysisPipeline,
    DescriptiveAnalyzer,
    RegressionTrendAnalyzer,
    DecompositionAnalyzer,
    MovingAverageSmoother
)

flights = TimeSeries.from_csv(
    "data/flights.csv",
    "passengers",
    label_columns=("year", "month")
)

pipeline = AnalysisPipeline(
    flights,
    [
        DescriptiveAnalyzer(),
        RegressionTrendAnalyzer(period=12),
        DecompositionAnalyzer(12)
    ],
    MovingAverageSmoother(3)
)

print(pipeline.report("Flight Analysis"))
```

The pipeline coordinates the selected analyzers and smoother. Each analyzer returns an `AnalysisResult`, and the reporting tools organize the results into readable tables.

## Running the Demo and Tests

Run the demonstration on the included flights dataset:

```bash
python demo.py
```

Run the test suite:

```bash
python -m unittest discover -s tests -v
```

Run the package through its command-line interface:

```bash
python -m trendlyzer data/flights.csv \
    --value passengers \
    --labels year month \
    --period 12
```

The command-line interface also supports options for selecting a numeric index, configuring hold-out and back-testing folds, choosing the report style, saving a report, and exporting individual CSV tables.

| Option | Description |
|---|---|
| `--index COL` | Selects a numeric time/index column. |
| `--period N` | Sets the seasonal period; the period can be detected from the ACF when omitted. |
| `--holdout N` | Sets the number of observations reserved for hold-out evaluation. |
| `--folds N` | Sets the number of rolling-origin back-testing folds. |
| `--style grid\|markdown` | Selects the report format. |
| `--out FILE` | Saves the report to a file. |
| `--csv-dir DIR` | Exports each report table as an individual CSV file. |

## Features

| Feature | Description |
|---|---|
| Descriptive Statistics | Calculates mean, median, mode, trimmed mean, geometric mean, harmonic mean, variance, standard deviation, percentiles, skewness, and kurtosis. |
| Trend Analysis | Measures linear and log-linear trends using regression, including standard errors, significance tests, and confidence intervals. |
| Mann-Kendall Test | Tests for monotonic trends using the Mann-Kendall test, including a seasonal version and Sen's slope. |
| Seasonality Analysis | Examines recurring patterns through seasonal summaries and classical decomposition. |
| Autocorrelation | Examines relationships between observations using ACF, PACF, and Ljung-Box diagnostics. |
| Stationarity Testing | Uses the Augmented Dickey-Fuller test on the original and differenced series. |
| Anomaly Detection | Identifies unusual observations using robust modified z-scores on decomposition residuals. |
| Smoother Evaluation | Compares individual and combined smoothing methods through rolling-origin back-testing. |
| Forecast Evaluation | Measures prediction performance using RMSE, MAE, MAPE, bias, skill, and other metrics. |
| Report Generation | Produces organized text, Markdown, and CSV tables. |

## Sample Dataset

Trendlyzer includes the Seaborn Flights dataset in `data/flights.csv`. It contains 144 monthly airline passenger observations from January 1949 to December 1960.

| Column | Description |
|---|---|
| `year` | Year of observation. |
| `month` | Month of observation. |
| `passengers` | Number of airline passengers. |

### Sample Analysis Results

The following values are taken from the included sample report, `examples/flights_report.txt`.

| Measurement | Result |
|---|---:|
| Observations | 144 monthly records |
| Mean | 280.3 |
| Median | 265.5 |
| Standard Deviation | 120.0 |
| Linear Trend | +2.657 passengers per time step |
| Log-linear Growth | +1.01% per time step |
| Seasonal Period | 12 months |
| Trend Strength | 0.99 |
| Seasonal Strength | 0.93 |

The analysis indicates an increasing passenger trend and strong seasonal patterns. July has the highest average passenger count, while November has the lowest. The decomposition procedure selects a multiplicative model because the seasonal swings increase with the series level.

### Example Report Preview

The following is an excerpt from the actual generated report included in `examples/flights_report.txt`:

```text
==============================================================================
 TIME SERIES DESCRIPTIVE ANALYTICS REPORT
==============================================================================
 Observations: 144  |  Span: 1949-Jan to 1960-Dec  |  Step: 1
 Seasonal period: 12

[1] Key findings
+--------------------------+--------------------------------------------------+
| Aspect                   | Finding                                          |
+--------------------------+--------------------------------------------------+
| Level                    | mean 280.3, median 265.5, SD 120.0               |
| Trend (regression)       | upward; linear slope +2.657 per step             |
| Cycle growth             | 12.79% compound growth per cycle                 |
| Seasonality              | period 12, multiplicative model                  |
| Stationarity             | level is non-stationary                           |
| Unusual points           | 4 flagged after removing trend and seasonality   |
+--------------------------+--------------------------------------------------+
```

The complete sample report is available in text and Markdown formats in `examples/`. Individual report tables are also exported as CSV files in `examples/tables/`.

## Smoothing Methods

Trendlyzer implements individual smoothing techniques as well as combinations of multiple methods.

| Class | Description |
|---|---|
| `MovingAverageSmoother` | Calculates averages over a trailing moving window. |
| `WeightedMovingAverageSmoother` | Applies different weights to observations in a moving window. |
| `ExponentialSmoother` | Applies simple exponential smoothing; its alpha parameter can be fitted. |
| `DoubleExponentialSmoother` | Applies Holt's linear trend method, with optional damping. |
| `HoltWintersSmoother` | Models level, trend, and additive or multiplicative seasonality. |
| `SeasonalNaiveSmoother` | Uses the previous season as a forecasting benchmark. |
| `ChainedSmoother` | Passes the output of one smoother to another. |
| `BlendedSmoother` | Combines multiple smoothing results using weights. |
| `DeseasonalizedSmoother` | Removes seasonality before smoothing and restores it afterward. |
| `TunedSmoother` | Re-fits smoother parameters using the training data supplied to it. |

Parameter fitting uses a bounded Nelder-Mead optimizer. `compare_smoothers()` evaluates candidate methods through rolling-origin back-testing, fitting each method on earlier observations and testing it on subsequent observations. This helps prevent information from the test portion from influencing parameter fitting.

### Sample Smoother Comparison

The following are selected results from the flights-data experiment using three rolling origins and a 12-month evaluation horizon. Methods are ranked by RMSE.

| Rank | Method | RMSE | MAPE (%) |
|---:|---|---:|---:|
| 1 | Holt-Winters Additive | 22.76 | 4.88 |
| 2 | Blend HW-add + HW-mult | 22.93 | 4.89 |
| 3 | Holt-Winters Multiplicative | 23.89 | 5.09 |
| 6 | Seasonal Naive (benchmark) | 38.99 | 8.06 |
| 12 | Moving Average (3) | 102.64 | 16.36 |

Lower RMSE and MAPE values indicate lower forecasting error. In this experiment, Holt-Winters Additive achieved the lowest RMSE and MAPE among the evaluated methods.

The experiment also illustrates that accounting for seasonality is important when forecasting a seasonal series. Combining methods can help when their components contribute different information, but a combination does not necessarily outperform its strongest individual method.

## Project Architecture

Trendlyzer separates time-series storage, statistical calculations, analysis, smoothing, evaluation, and reporting into individual modules. `TimeSeries` stores and validates the observations. Analyzer classes perform specific statistical and time-series analyses, while smoother classes apply different smoothing or forecasting methods. `AnalysisPipeline` coordinates the selected components, and the reporting module organizes their results into tables.

This modular design allows users to combine different analyzers and smoothers within a single workflow.

### Project Structure

```text
GCLIFE/
│
├── trendlyzer/
│   ├── timeseries.py
│   ├── stats.py
│   ├── special.py
│   ├── decomposition.py
│   ├── optimize.py
│   ├── smoothers.py
│   ├── analyzers.py
│   ├── timeseries_analyzers.py
│   ├── pipeline.py
│   ├── evaluation.py
│   ├── report.py
│   ├── workflow.py
│   └── __main__.py
│
├── tests/
├── data/
│   └── flights.csv
├── examples/
│   ├── flights_report.txt
│   ├── flights_report.md
│   └── tables/
│
├── demo.py
├── setup.py
├── pyproject.toml
├── LICENSE
└── README.md
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `timeseries.py` | Stores and validates immutable time-series observations, indices, and optional labels. |
| `stats.py` | Implements descriptive statistics, regression, trend tests, autocorrelation, stationarity tests, and related calculations. |
| `special.py` | Provides probability distribution functions used in statistical tests. |
| `decomposition.py` | Handles classical seasonal decomposition, seasonal indices, and component strengths. |
| `optimize.py` | Implements bounded Nelder-Mead parameter optimization. |
| `smoothers.py` | Contains base, individual, tuned, and combined smoothing methods. |
| `analyzers.py` | Defines the original analyzer classes and shared analyzer interface. |
| `timeseries_analyzers.py` | Implements the descriptive and time-series-specific analysis classes. |
| `pipeline.py` | Coordinates the time series, analyzers, and smoother through `AnalysisPipeline`. |
| `evaluation.py` | Handles rolling-origin back-testing, hold-out evaluation, and forecast error metrics. |
| `report.py` | Generates and exports report tables in text, Markdown, and CSV formats. |
| `workflow.py` | Organizes the complete analysis workflow and full report generation. |
| `__main__.py` | Provides command-line execution. |

### Class Diagram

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
    BaseAnalyzer <|-- CycleSummaryAnalyzer
    BaseAnalyzer <|-- RegressionTrendAnalyzer
    BaseAnalyzer <|-- MannKendallAnalyzer
    BaseAnalyzer <|-- AutocorrelationAnalyzer
    BaseAnalyzer <|-- DecompositionAnalyzer
    BaseAnalyzer <|-- StationarityAnalyzer
    BaseAnalyzer <|-- ResidualAnomalyAnalyzer

    AnalysisPipeline o-- TimeSeries
    AnalysisPipeline o-- BaseAnalyzer
    AnalysisPipeline o-- BaseSmoother
    AnalysisPipeline ..> AnalysisResult
    AnalysisResult o-- Table
    Report o-- Table
```

## OOP Concepts Used

| Concept | Implementation |
|---|---|
| Encapsulation | `TimeSeries` manages validated, immutable observations and related time information. |
| Inheritance | Specialized analyzers and smoothers inherit from their respective base classes. |
| Polymorphism | Different analyzers and smoothers implement shared interfaces and can be used through common pipeline structures. |
| Abstraction | Base classes define common structures and behaviors for analyzers and smoothers. |
| Composition | `AnalysisPipeline` combines a time series, analyzers, and a smoother. Combined smoother classes also contain and apply other smoother components. |

## Testing and Validation

The test suite contains **78 tests**, covering:

- Time-series validation, immutability, indexing, and CSV loading.
- Descriptive statistics and probability distribution calculations.
- Regression, Mann-Kendall testing, autocorrelation, and stationarity analysis.
- Seasonal decomposition and anomaly detection.
- Individual and combined smoothing methods.
- Parameter tuning, rolling-origin back-testing, and forecast evaluation.
- Report generation, command-line execution, and edge cases.

The test suite was run using:

```bash
python -m unittest discover -s tests -v
```

**Verified result: 78 passed, 0 failed.**

Selected statistical results are cross-checked against NumPy and SciPy. Seasonal decomposition is tested against R's `decompose()` results, and the Augmented Dickey-Fuller implementation is checked against a known statsmodels result. Smoothing and forecasting methods are also tested using series with known expected behavior.

These external tools are used for development and validation; they are not required to run Trendlyzer's core calculations.

The project is configured as a Python package using `pyproject.toml` and setuptools, with version 0.2.0.

## Limitations and Edge Cases

- **Minimum observations:** The full seasonal report requires at least two complete cycles. For example, a period of 12 requires at least 24 observations.
- **Seasonality detection:** If no repeating period is detected, the user must provide a period through `period=` or `--period`.
- **Constant or perfectly repeating series:** When there is no variation to measure, trend or seasonal strengths are reported as zero. Undefined percentage and skill values are left blank or shown as `n/a`.
- **Non-positive values:** Multiplicative decomposition requires positive observations. The additive model is used when values are zero or negative.
- **Short training windows:** Holt-Winters requires two complete seasons. Methods that cannot be evaluated on a particular back-test window are left unranked while other methods continue.
- **Regular spacing:** Time points must be numeric, chronological, and evenly spaced. The CSV loader does not automatically sort observations or fill missing time points.
- **Classical decomposition:** Decomposition does not produce trend and residual estimates at the series boundaries, so residual-based anomaly analysis covers fewer observations than the original series.
- **Parameter optimization:** Nelder-Mead tuning may converge to a local optimum.
- **Mann-Kendall computation:** The implementation is quadratic in the number of observations, which is suitable for the relatively short series targeted by this library.

## Project Team

**Group 7**

### Roles and Responsibilities

| Member | Role | Module and Assigned Classes |
|---|---|---|
| **Bautista, Michael** | Group Leader, Developer | `pipeline.py`: `AnalysisPipeline`, `AnalysisResult`; pipeline coordination and overall submissions. |
| **Advincula, Kathleen** | Developer | `timeseries.py`: `TimeSeries` and its dunder methods. |
| **Ranara, Hermae** | Developer | `smoothers.py`: `BaseSmoother`, `MovingAverageSmoother`, `ExponentialSmoother`; `analyzers.py`: `StatisticsAnalyzer`. |
| **Apidol, John Timothy** | Developer | `analyzers.py`: `BaseAnalyzer`, `TrendAnalyzer`, `AnomalyAnalyzer`. |
| **Sumoroy, Harry** | Testing and Documentation | `tests/`, `demo.py`, `README.md`, `LICENSE`, `setup.py`, TestPyPI and PyPI release. |

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
