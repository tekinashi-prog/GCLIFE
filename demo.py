"""Run from any directory with python demo.py."""
from pathlib import Path
from trendlyzer import TimeSeries, AnalysisPipeline


def main():
    root = Path(__file__).resolve().parent
    data = TimeSeries.from_monthly_csv(root / "data/flights.csv", "passengers")
    pipeline = AnalysisPipeline(data, period=12)
    print(pipeline.summary())
    for row in pipeline.compare():
        print(f"{row['Smoother']:<30} mean {row['Mean']:.2f} | {row['Trend']} | flags {row['Flags']}")
    pipeline.plot(root / "outputs/trend.svg")
    print(pipeline.report(root / "outputs", "Monthly airline passengers (thousands)"))


if __name__ == "__main__":
    main()
