# How to explain Trendlyzer

## Walk through one example

Ask whether the rise in monthly passenger traffic persists after smoothing. Run demo.py and open outputs/report.html. The three lines retain the upward direction. Look at March 1960 in the original series. The observation of 419 thousand passengers was unusually low relative to its estimated trend and season, even though it was above the overall mean.

## How the objects work together

- **Encapsulation.** TimeSeries validates values and time gaps before exposing read-only tuples through properties. It supports len(series), series[i], iteration, equality and repr(series).
- **Abstraction and inheritance.** BaseAnalyzer defines analyze(). BaseSmoother defines smooth(). WeightedMovingAverageSmoother reuses the moving window and overrides its averaging rule.
- **Polymorphism.** The pipeline calls each analyzer through the same interface. Each method decides how to compute its own result.
- **Composition.** AnalysisPipeline holds a series, a collection of analyzers and a collection of smoothers. Reports use the same calculations as direct calls.

## Five tables

1. **Statistics.** Mean is the sum divided by count. Median uses the middle of the sorted readings. Sample variance divides squared deviations by n − 1. Standard deviation is its square root. Range is maximum minus minimum. Skewness and excess kurtosis use standardized third and fourth moments, with 3 subtracted from the fourth. A constant series has undefined standardized moments.
2. **Patterns.** The fitted slope is the sum of paired deviations divided by the sum of squared time deviations. Absolute slopes up to 0.1 reading units per time unit are classified as stable. Choose a meaningful tolerance for other scales with TrendAnalyzer(tolerance=...). The period is supplied by the analyst. Centered moving averages remove the trend. Average deviations by seasonal position give additive effects. For positive readings, a multiplicative alternative uses ratios. The method with less relative residual noise is used. Seasonal strength measures how much detrended variation the seasonal component explains. A value near one indicates a close fit. Longer swings are screened separately using detrended moving averages. A candidate needs at least three repetitions, a lag of two seasons or more, a local autocorrelation peak of at least 0.4 and a half-lag correlation at most −0.2. These are exploratory rules.
3. **Stationarity.** A first difference subtracts the preceding observation. A seasonal difference subtracts the observation one period earlier. The augmented Dickey–Fuller test uses a constant and chooses lag length by AIC. Its approximate 5% cutoff is −2.86. The original flights series fails to reject a unit root. Seasonal differencing yields −3.383 and rejects it. This test alone cannot establish every property of stationarity. The report skips samples below 20 readings, constant inputs and singular regressions.
4. **Anomalies.** Each residual is compared with the median residual. Multiply the deviation by 0.6745 and divide by the median absolute deviation. Absolute scores over 3.5 are flagged for review. No score is available with zero MAD. Centering excludes six dates at each end for period 12.
5. **Comparison.** For readings 1, 2, 3, a moving average gives 2. Weights 1, 2, 3 give 14/6. Exponential smoothing starts at 1 and averages each new observation with the previous smoothed value at alpha 0.5, giving 1, 1.5, 2.25. The first two methods need three readings, so comparison begins on the third date. The report compares mean, median, sample SD, sample variance, range, slope, direction and flag count.

## Adapt the comparison

```python
from trendlyzer import (AnalysisPipeline, MovingAverageSmoother,
                        WeightedMovingAverageSmoother, ExponentialSmoother)

methods = {"Simple": MovingAverageSmoother(5),
           "Weighted": WeightedMovingAverageSmoother(5),
           "Exponential": ExponentialSmoother(0.3)}
print(AnalysisPipeline(series, period=12, smoothers=methods).compare())
```

Use the series from the README. Custom smoothers must preserve the original trailing dates. Only the common suffix is compared.
