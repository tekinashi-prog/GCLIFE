# Trendlyzer

A lightweight Python toolkit for descriptive time-series analysis. Compare three smoothers over the same dates, measure seasonal patterns and inspect unusual observations. Python 3.10 or newer. No third-party runtime dependencies.

## Run the example

Clone this repository or extract its ZIP. Open a terminal in the folder containing demo.py. Run these commands.

```sh
python demo.py
python -m unittest discover -s tests -v
```

Open **outputs/report.html** directly in a browser. The demo also writes an SVG chart and five CSV files. To install for use outside this folder, run `python -m pip install .`. The wheel installs the library alone. The source folder contains the example data and demo.

## Analyze monthly data

```python
from trendlyzer import TimeSeries, AnalysisPipeline

series = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
pipeline = AnalysisPipeline(series, period=12)
results = pipeline.run()
print(pipeline.summary())
print(pipeline.compare())
pipeline.plot("outputs/trend.svg")
pipeline.report("outputs", "Monthly airline passengers (thousands)")
```

The sample is the seaborn flights dataset supplied with this project. Each row contains year, month and passengers in thousands. The monthly loader rejects missing, repeated or reversed months. Use an English abbreviation such as Jan or a number from 1 to 12. For other regular series, use `TimeSeries.from_csv("sales.csv", "sales", index_column="week")`. Without an index column the generic reader uses row order and cannot detect calendar gaps.

Choose the number of readings in one season, such as 4 for quarterly data with a yearly pattern. The default comparison needs four readings. Seasonal decomposition needs two complete periods after any smoothing warm-up. A missing result appears as N/A or an empty CSV cell. For very short series use run() directly.

## What the flights example shows

Across 144 months, the fitted slope is about 2.66 thousand additional passengers per month. All three smoothers retain an upward trend on the 142 shared dates. The original series has four unusual residuals. Smoothing changes which observations stand out, so a smaller flag count alone cannot determine which method to choose.

![Three smoothing methods compared with observed passenger counts](outputs/trend.svg)

## Project map

| Module | Responsibility |
| --- | --- |
| `__init__.py` | Public imports and version |
| cleaning.py | Immutable TimeSeries, CSV loading and checks |
| stats.py | Statistical formulas, decomposition and ADF calculations |
| smoothers.py | Base class and three smoothing algorithms |
| analyzers.py | Base class and five analyses |
| pipeline.py | Run analyses and align dates for comparison |
| visualization.py | HTML, CSV and SVG output |
| utils.py | Shared validation |

See [the methods and OOP guide](docs/guide.md), [class diagram](docs/classes.png) and [sequence diagram](docs/sequence.md).

## Moving from 0.5.1

This is a smaller, API-breaking release. Start in a fresh folder to avoid mixing old modules. Replace full_report() with AnalysisPipeline(series, period=12).report(). Individual analyzers now return dictionaries. The earlier forecasting study, combined smoothers, forecasting CLI, extra tests of statistical significance and automated tuning remain in the previous release. The new release focuses on descriptive analysis and makes no forecasts.

## Build

Use a virtual environment with setuptools 77 or newer. The optional development tools are used only to package and validate releases.

```sh
python -m pip install build twine
python -m build
python -m twine check dist/*
```

Build artifacts in dist/ are ignored by Git. The build commands do not publish to PyPI.

MIT license. See LICENSE.
