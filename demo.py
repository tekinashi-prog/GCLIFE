"""Demonstration of Trendlyzer on the seaborn 'flights' data.

The data are monthly airline passengers from 1949 to 1960 (data/flights.csv, 144 rows).
Run it from any folder:   python demo.py

It shows three things, from simplest to most hands-on:
  1. One call that builds the complete tabular report.
  2. A custom pipeline where you choose the analyzers and a combination of smoothers.
  3. Your own smoother experiment (single methods versus combinations).

The file data/flights.csv has the same columns as seaborn.load_dataset("flights"). To rebuild it:
    sns.load_dataset("flights").to_csv("data/flights.csv", index=False)
"""
import os

from trendlyzer import (TimeSeries, AnalysisPipeline, DescriptiveAnalyzer, RegressionTrendAnalyzer,
                        MannKendallAnalyzer, DecompositionAnalyzer, HoltWintersSmoother,
                        ExponentialSmoother, DoubleExponentialSmoother, ChainedSmoother,
                        BlendedSmoother, DeseasonalizedSmoother, MovingAverageSmoother,
                        TunedSmoother, compare_smoothers)
from trendlyzer.workflow import full_report

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "flights.csv")
OUTPUTS = os.path.join(ROOT, "outputs")


def main():
    """Load the flights CSV, print the full report, then try a custom pipeline and experiment."""
    os.makedirs(OUTPUTS, exist_ok=True)
    flights = TimeSeries.from_monthly_csv(DATA, "passengers")
    print(f"Loaded {len(flights)} monthly readings from {os.path.basename(DATA)}\n")

    # 1) Everything in one call (also available as: python -m trendlyzer data/flights.csv ...)
    report = full_report(flights, period=12, reserve=True, future=12, title="Monthly airline passengers (thousands)")
    report.save_html(os.path.join(OUTPUTS, "flights_report.html"), flights)
    report.save_charts(OUTPUTS, flights)
    print(report)
    report.save(os.path.join(OUTPUTS, "flights_report.txt"))      # plain-text tables
    report.save(os.path.join(OUTPUTS, "flights_report.md"))       # Markdown tables
    report.save_csv(os.path.join(OUTPUTS, "tables"))              # one CSV file per table

    # 2) A custom pipeline: pick the analyzers and a smoothing combination yourself
    combo = ChainedSmoother([MovingAverageSmoother(3), lambda s: DoubleExponentialSmoother.fit(s)])
    custom = AnalysisPipeline(flights, [DescriptiveAnalyzer(), RegressionTrendAnalyzer(period=12),
                                        MannKendallAnalyzer(12), DecompositionAnalyzer(12)], combo)
    print(custom.report("Custom pipeline: MA(3) then tuned Holt"))

    # 3) Your own smoother experiment: single methods against combinations
    mine = [("Holt-Winters (mult.)", TunedSmoother(lambda s: HoltWintersSmoother.fit(s, 12, "multiplicative"))),
            ("Deseasonalized EMA", DeseasonalizedSmoother(lambda s: ExponentialSmoother.fit(s), 12)),
            ("Blend of the two", BlendedSmoother([
                TunedSmoother(lambda s: HoltWintersSmoother.fit(s, 12, "multiplicative")),
                DeseasonalizedSmoother(lambda s: ExponentialSmoother.fit(s), 12)]))]
    print(compare_smoothers(flights, mine, holdout=12, folds=3).tables[0].to_text())


if __name__ == "__main__":
    main()
