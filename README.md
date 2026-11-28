# Trendlyzer

Trendlyzer is a lightweight Python toolkit for analyzing observations recorded at regular intervals, such as daily café sales. It summarizes a time series, smooths short-term fluctuations, classifies its trend and flags unusual observations. Version 0.1.0 supports numeric time indexes such as day numbers and requires Python 3.10 or later. All runtime calculations use the standard library.

## Install and run

In a clone of the Group 7 GCLIFE repository, enter the outer `trendlyzer` directory. From the folder containing this README and pyproject.toml, run:

```sh
python -m pip install .
python demo.py
python -m unittest discover -s tests -v
```

For development, run `python -m pip install -e .` so edits are available immediately.

## Example

```python
from trendlyzer import (
    TimeSeries, StatisticsAnalyzer, TrendAnalyzer, AnomalyAnalyzer,
    MovingAverageSmoother, AnalysisPipeline,
)

sales = TimeSeries([10, 12, 14, 16, 18], [1, 2, 3, 4, 5])
pipeline = AnalysisPipeline(
    series=sales,
    analyzers=[StatisticsAnalyzer(), TrendAnalyzer(), AnomalyAnalyzer()],
    smoother=MovingAverageSmoother(window=3),
)
for result in pipeline.run():
    print(result.label, result.value)
```

Expected output:

```text
Mean 14
Trend upward
Anomalies 0
Smoothed (12, 14, 16)
```

Call `pipeline.summary()` to display additional details, including the median, minimum, maximum, population standard deviation, fitted slope and time indexes for the moving averages. Call `result.to_dict()` to reuse a result in another program.

## Modules and class design

| Module | Classes | Responsibility |
| --- | --- | --- |
| timeseries.py | TimeSeries | Validates and stores numeric observations and a regularly spaced increasing index. |
| smoothers.py | BaseSmoother, MovingAverageSmoother, ExponentialSmoother | Defines a shared smoothing interface and implements two algorithms. |
| analyzers.py | BaseAnalyzer, StatisticsAnalyzer, TrendAnalyzer, AnomalyAnalyzer | Defines the analysis interface and implements three analyses. |
| pipeline.py | AnalysisPipeline, AnalysisResult | Runs the selected analyses and represents each output with a label, value and details. |

```mermaid
classDiagram
    BaseSmoother <|-- MovingAverageSmoother
    BaseSmoother <|-- ExponentialSmoother
    BaseAnalyzer <|-- StatisticsAnalyzer
    BaseAnalyzer <|-- TrendAnalyzer
    BaseAnalyzer <|-- AnomalyAnalyzer
    AnalysisPipeline o-- TimeSeries
    AnalysisPipeline o-- BaseAnalyzer
    AnalysisPipeline o-- BaseSmoother
    AnalysisPipeline ..> AnalysisResult
```

TimeSeries uses immutable tuples and read-only accessors. It supports length, indexing, equality and a readable representation. Each analyzer overrides analyze(), and each smoother overrides smooth(). AnalysisPipeline holds the selected objects and calls their shared interfaces.

## How to interpret results

- **Statistics.** The mean is the main value. The result details hold the median, minimum, maximum and population standard deviation.
- **Moving average.** Each complete window is labeled by its final time point. A window of three returns its first value on the third observation. A window larger than the series raises ValueError.
- **Exponential smoothing.** The first output equals the first reading. Each later output combines the newest reading (weight alpha) and previous smoothed output (weight 1 − alpha). Valid alpha values are greater than zero and at most one.
- **Trend.** The least-squares slope measures change per index unit. The default stable band includes slopes from −0.1 through +0.1. A single observation returns “insufficient data.”
- **Anomalies.** Absolute population z-scores strictly above the threshold (default 3) flag high and low readings. Constant series return zero flags. Analyzers always use the original series; optional smoothing produces a separate result.

## Build and release

From a clean checkout, install release tools and build the source archive and wheel:

```sh
python -m pip install build twine
python -m build
python -m twine check dist/*
```

The release owner confirms the distribution name and uploads to TestPyPI first. After verifying an installation in a fresh environment, the owner can upload the same distribution files to PyPI. Use the corresponding account for each upload.

```sh
python -m twine upload --repository testpypi dist/*
python -m twine upload dist/*
```

After publication under the proposed name, the public installation command is `python -m pip install trendlyzer==0.1.0`.

## Project team

Group 7: Harry M. Sumoroy (leader), Advincula, Apidol, Bautista and Ranara.

## License

MIT. See [LICENSE](LICENSE).
