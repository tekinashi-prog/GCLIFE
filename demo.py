"""Demonstrate four analyses of daily cafe sales."""
from trendlyzer import (TimeSeries, StatisticsAnalyzer, TrendAnalyzer,
                        AnomalyAnalyzer, MovingAverageSmoother, AnalysisPipeline)


def main():
    """Summarize five days of sales and detect a spike in a longer series."""
    sales = TimeSeries([10, 12, 14, 16, 18], range(1, 6))
    pipeline = AnalysisPipeline(sales, [StatisticsAnalyzer(), TrendAnalyzer(),
                                        AnomalyAnalyzer()], MovingAverageSmoother(3))
    print(pipeline.summary())
    longer = TimeSeries([10]*11 + [100], range(1, 13))
    print("Spike example:", AnomalyAnalyzer().analyze(longer).to_dict())


if __name__ == "__main__":
    main()
