# Custom pipelines and combinations

Run this example from the repository root. It preserves the two optional experiments from the earlier demo. The first combines a moving average with a fitted trend model. The second compares two methods and their blend. It uses all three final windows for ranking, so its last window is part of selection. Use the main demo for the separately reserved test.

```python
from trendlyzer import (TimeSeries, AnalysisPipeline, DescriptiveAnalyzer, RegressionTrendAnalyzer,
                        MannKendallAnalyzer, DecompositionAnalyzer, HoltWintersSmoother,
                        ExponentialSmoother, DoubleExponentialSmoother, ChainedSmoother,
                        BlendedSmoother, DeseasonalizedSmoother, MovingAverageSmoother,
                        TunedSmoother, compare_smoothers)

flights = TimeSeries.from_monthly_csv("data/flights.csv", "passengers")
# 1. A custom pipeline: pick the analyzers and a smoothing combination yourself
combo = ChainedSmoother([MovingAverageSmoother(3), lambda s: DoubleExponentialSmoother.fit(s)])
custom = AnalysisPipeline(flights, [DescriptiveAnalyzer(), RegressionTrendAnalyzer(period=12),
                                    MannKendallAnalyzer(12), DecompositionAnalyzer(12)], combo)
print(custom.report("Custom pipeline: MA(3) then tuned Holt"))

# 2. Your own smoother experiment: single methods against combinations
mine = [("Holt-Winters (mult.)", TunedSmoother(lambda s: HoltWintersSmoother.fit(s, 12, "multiplicative"))),
        ("Deseasonalized EMA", DeseasonalizedSmoother(lambda s: ExponentialSmoother.fit(s), 12)),
        ("Blend of the two", BlendedSmoother([
            TunedSmoother(lambda s: HoltWintersSmoother.fit(s, 12, "multiplicative")),
            DeseasonalizedSmoother(lambda s: ExponentialSmoother.fit(s), 12)]))]
print(compare_smoothers(flights, mine, holdout=12, folds=3).tables[0].to_text())
```

The [analysis guide](analysis-guide.md) explains tuning, residual scoring and the interpretation of the tests.
