# Trendlyzer

**Can we forecast next year’s passenger traffic more accurately than by repeating last year’s numbers?**

Trendlyzer is a Python library that checks time-series data, compares smoothing methods and tests forecasts. The example uses 144 months of airline traffic from 1949 to 1960, measured in thousands of passengers.

## Run the demo

Use Python 3.10 or later from the repository root. The demo works offline with no third-party runtime dependencies.

```bash
python demo.py
```

Read the short summary in your terminal. Open [the dashboard](outputs/flights_report.html) locally to explore the charts and tables. On GitHub, open the [full Markdown report](outputs/flights_report.md). To print all 21 tables, run `python demo.py --full`.

## Three questions the demo answers

1. **What changed?** Passenger counts rose over time. Seasonal peaks recur each year. Four unusual readings remain after accounting for trend and seasonality.
2. **How does smoothing affect the data?** Simple, weighted and exponential smoothing all show growth. The [comparison table](outputs/tables/14_analyzer_results_by_smoother.csv) measures eight properties over the same 142 months.
3. **Which forecast worked best?** Multiplicative Holt-Winters ranked first among 14 methods over 1957–1959. The program then compared it with the previous year's values on a separate year, 1960.

![Actual monthly traffic and two forecasts for 1960, in thousands of passengers](outputs/reserved-test.svg)

| 1960 forecast | Typical absolute error (MAE) | Root mean squared error (RMSE) |
| --- | ---: | ---: |
| Multiplicative Holt-Winters | 11.61 | 16.88 |
| Repeat the previous year | 47.83 | 50.71 |

Both errors are in thousands of passengers. Lower is better. RMSE gives larger misses more weight. The model overestimated March by about 44 thousand, and the simpler method won in 1958. One reserved year limits what we can conclude. The [1961 estimates](outputs/tables/21_future_forecast.csv) are projections because the sample ends in 1960.

## Use the library

Install the local checkout with `python -m pip install .`. Run this example from the repository root.

```python
from trendlyzer import TimeSeries, full_report

data = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
report = full_report(data, period=12, reserve=True, future=12)
print(report.summary())
report.save_html("report.html", data)
```

For your own [CSV](data/flights.csv), use one row per month with columns such as `year,month,sales` and replace `passengers` with `sales`. The monthly loader checks for gaps and duplicates. This example requires at least 60 months for the three selection windows and final test. For shorter data, try the [basic pipeline](docs/use_cases.md#1-summarize-a-short-series).

## How the objects work together

| Object | Responsibility | OOP concept |
| --- | --- | --- |
| TimeSeries | Protects observations and supports length, indexing and iteration | Encapsulation and dunder methods |
| AnalysisPipeline | Holds a series and calls each analyzer’s analyze method | Composition and polymorphism |
| DescriptiveAnalyzer and CyclicityAnalyzer | Implement different calculations through BaseAnalyzer | Inheritance and overriding |
| ForecastStudy | Evaluates interchangeable forecasting methods on the same dates | Polymorphism |
| Report | Collects tables and exports summaries, charts and reports | Composition |

[Class diagram](docs/classes.png) · [Sequence diagram](docs/sequence_diagram.md) · [Six use cases](docs/use_cases.md) · [Advanced examples](docs/advanced.md) · [Methods and limitations](docs/analysis-guide.md)

Run the tests with `python -m unittest discover -s tests -v`.

## Contributors

| Member | Role | Responsibilities |
| --- | --- | --- |
| **Bautista, Michael** | Group Leader, Developer | Pipeline, reporting, forecast evaluation, workflow, and CLI |
| **Advincula, Kathleen** | Developer | TimeSeries implementation, CSV loading, and testing |
| **Ranara, Hermae** | Developer | Smoothing methods, parameter optimization, and testing |
| **Apidol, John** | Developer | Statistical analysis, trend, anomaly, and time-series analyzers |
| **Sumoroy, Harry** | Testing and Documentation | Testing, documentation, sample data, examples, and package release |

See [CONTRIBUTING.md](CONTRIBUTING.md) for the review process.

## License

[MIT License](LICENSE)
