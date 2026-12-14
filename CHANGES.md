# Version 0.5.1

- Added Report.save_charts for scalable SVG export.
- Moved the demo results from examples to outputs.
- Added a GitHub quick start, runnable use cases and a sequence diagram.
- Added three standalone chart tests.

# Version 0.5.0

- Separated model selection and final testing with ForecastStudy and --reserve.
- Added monthly gap detection, calendar projections and a second dashboard chart.
- Corrected constant regressions, exact negative slopes, invalid lags and duplicate candidates.
- Updated the flights example to 21 tables. Its winner changed because the selection years changed.
- Added 13 tests including a check that changing reserved observations cannot alter selection.

# Version 0.4.0

- Added a three-row comparison on common dates with configurable smoothers and analyzers.
- Added an exploratory longer-cycle screen alongside fixed seasonal summaries.
- Replaced remaining Python statistics imports with local formulas.
- Added eight tests and regenerated all 19 report tables.

# Version 0.3.0

- Added standalone HTML charts, expandable tables and optional future forecasts.
- Fixed percentage errors for zero actuals, rejected unequal forecast lengths and restricted rankings to common windows.
- Improved CSV diagnostics, CLI output handling, equality and hashing, and statistical interpretations.
- Added regression tests, a GitHub Actions workflow and source distribution inputs.

## Previous changes


Every item below was a crash (a `ZeroDivisionError` or `TypeError`) in the full report on awkward data.
All are covered by `tests/test_edge_cases.py`.

| File | Problem | Fix |
| --- | --- | --- |
| `decomposition.py` | `strengths()` divided by zero for constant or perfectly repeating series | New helper `_share()` returns 0 when there is no variation to measure |
| `smoothers.py` | `HoltWintersSmoother.fit()` crashed on fewer than two seasons | It now checks its data first and raises a clear `ValueError`, which the back-test already skips |
| `evaluation.py` | Roughness and skill score divided by zero (constant series, perfect benchmark) | Both are left blank (`n/a`) when undefined |
| `timeseries_analyzers.py` | `CycleSummaryAnalyzer` divided by a zero mean | Percentages are left blank when the mean is zero |
| `workflow.py` | Key findings formatted `None` values; a period longer than half the series crashed deep inside | `_num()` prints `n/a`; `full_report()` checks length first and explains what is needed |
| `__main__.py` | Bad input printed a traceback | Prints `trendlyzer: error: ...` and exits with code 2 |

Demo: `demo.py` now analyzes only `data/flights.csv` (the old five-point cafe-sales demo and the separate
`demo_flights.py` were merged into it), and it runs from any folder.

Also: docstrings for the last four undocumented functions, a closed-file fix in one test, and two README sections
(limits and edge cases, where to start reading). Test count: 61 to 78. A sweep of 1,313 reports over 12 data shapes,
14 lengths and 6 periods now gives a report or a clear `ValueError` every time.
