# Monthly airline passengers (thousands)

- Observations: 144  |  Span: 1949-Jan to 1960-Dec  |  Step: 1
- Seasonal period: 12

## 1. Key findings

| Aspect                   | Finding                                                                                           |
| ------------------------ | ------------------------------------------------------------------------------------------------- |
| Level                    | mean 280.3, median 265.5, SD 120.0 (CV 42.8%), skewness +0.58                                     |
| Trend (regression)       | upward; linear slope +2.657 per time unit (R2 0.854, p <0.0001); growth +1.01% per time unit      |
| Cycle growth             | 12.79% compound growth per cycle                                                                  |
| Trend (Mann-Kendall)     | increasing; Sen slope +2.520 per time unit                                                        |
| Seasonality              | period 12, multiplicative model, seasonal strength 0.93, trend strength 0.99                      |
| Longer cycles            | No clear longer cycle                                                                             |
| Memory                   | lag-1 autocorrelation 0.948; Ljung-Box p <0.0001                                                  |
| Stationarity             | Level ADF fails to reject a unit root at 5%                                                       |
| Unusual points           | 4 flagged after removing trend and seasonality                                                    |
| Best smoother/forecaster | Holt-Winters multiplicative: mean fold RMSE 21.63, MAPE 4.99%, 40% lower RMSE than seasonal naive |
| Reserved test            | RMSE 16.88 vs 50.71 for seasonal naive                                                            |

## 2. Descriptive statistics

| Group            | Statistic                    |     Value |
| ---------------- | ---------------------------- | --------: |
| Central tendency | Mean                         |  280.2986 |
|                  | Median                       |  265.5000 |
|                  | Mode (exact)                 |  229.0000 |
|                  | Trimmed mean (10% each tail) |  271.4483 |
|                  | Geometric mean               |  255.2328 |
|                  | Harmonic mean                |  231.6591 |
| Dispersion       | Std deviation (sample)       |  119.9663 |
|                  | Variance (sample)            | 14,391.92 |
|                  | Range                        |  518.0000 |
|                  | Interquartile range          |  180.5000 |
|                  | Median abs. deviation        |   90.0000 |
|                  | Coefficient of variation %   |   42.7995 |
| Shape            | Skewness                     |    0.5771 |
|                  | Excess kurtosis              |   -0.3938 |
| Position         | Minimum                      |  104.0000 |
|                  | 5th percentile               |  121.6000 |
|                  | 1st quartile                 |  180.0000 |
|                  | 3rd quartile                 |  360.5000 |
|                  | 95th percentile              |  488.1500 |
|                  | Maximum                      |  622.0000 |
| Size             | Observations                 |       144 |

*Distribution is right-skewed (mean above median); excess kurtosis -0.39 means near-normal tails. These describe the level distribution and ignore time order.*

## 3. Summary by cycle

| Cycle | Starts   |  n |     Mean |   Median | Std dev |      Min |      Max |    Total | Mean change % |
| ----: | -------- | -: | -------: | -------: | ------: | -------: | -------: | -------: | ------------: |
|     1 | 1949-Jan | 12 | 126.6667 | 125.0000 | 13.7201 | 104.0000 | 148.0000 | 1,520.00 |             - |
|     2 | 1950-Jan | 12 | 139.6667 | 137.5000 | 19.0708 | 114.0000 | 170.0000 | 1,676.00 |       10.2632 |
|     3 | 1951-Jan | 12 | 170.1667 | 169.0000 | 18.4383 | 145.0000 | 199.0000 | 2,042.00 |       21.8377 |
|     4 | 1952-Jan | 12 | 197.0000 | 192.0000 | 22.9664 | 171.0000 | 242.0000 | 2,364.00 |       15.7689 |
|     5 | 1953-Jan | 12 | 225.0000 | 232.0000 | 28.4669 | 180.0000 | 272.0000 | 2,700.00 |       14.2132 |
|     6 | 1954-Jan | 12 | 238.9167 | 231.5000 | 34.9245 | 188.0000 | 302.0000 | 2,867.00 |        6.1852 |
|     7 | 1955-Jan | 12 | 284.0000 | 272.0000 | 42.1405 | 233.0000 | 364.0000 | 3,408.00 |       18.8699 |
|     8 | 1956-Jan | 12 | 328.2500 | 315.0000 | 47.8618 | 271.0000 | 413.0000 | 3,939.00 |       15.5810 |
|     9 | 1957-Jan | 12 | 368.4167 | 351.5000 | 57.8909 | 301.0000 | 467.0000 | 4,421.00 |       12.2366 |
|    10 | 1958-Jan | 12 | 381.0000 | 360.5000 | 64.5305 | 310.0000 | 505.0000 | 4,572.00 |        3.4155 |
|    11 | 1959-Jan | 12 | 428.3333 | 406.5000 | 69.8301 | 342.0000 | 559.0000 | 5,140.00 |       12.4234 |
|    12 | 1960-Jan | 12 | 476.1667 | 461.0000 | 77.7371 | 390.0000 | 622.0000 | 5,714.00 |       11.1673 |

*Compound growth of cycle means across 12 full cycles: 12.79% per cycle.*

## 4. Summary by season position

| Season |  n |     Mean |   Median |  Std dev |      Min |      Max |    CV % | Index (overall=100) |
| ------ | -: | -------: | -------: | -------: | -------: | -------: | ------: | ------------------: |
| Jan    | 12 | 241.7500 | 223.0000 | 101.0330 | 112.0000 | 417.0000 | 41.7923 |             86.2473 |
| Feb    | 12 | 235.0000 | 214.5000 |  89.6194 | 118.0000 | 391.0000 | 38.1359 |             83.8392 |
| Mar    | 12 | 270.1667 | 251.5000 | 100.5592 | 132.0000 | 419.0000 | 37.2212 |             96.3853 |
| Apr    | 12 | 267.0833 | 252.0000 | 107.3748 | 129.0000 | 461.0000 | 40.2027 |             95.2853 |
| May    | 12 | 271.8333 | 252.0000 | 114.7399 | 121.0000 | 472.0000 | 42.2096 |             96.9799 |
| Jun    | 12 | 311.6667 | 289.5000 | 134.2199 | 135.0000 | 535.0000 | 43.0652 |            111.1909 |
| Jul    | 12 | 351.3333 | 333.0000 | 156.8273 | 148.0000 | 622.0000 | 44.6377 |            125.3425 |
| Aug    | 12 | 351.0833 | 320.0000 | 155.7833 | 148.0000 | 606.0000 | 44.3722 |            125.2533 |
| Sep    | 12 | 302.4167 | 285.5000 | 123.9541 | 136.0000 | 508.0000 | 40.9879 |            107.8909 |
| Oct    | 12 | 266.5833 | 251.5000 | 110.7450 | 119.0000 | 461.0000 | 41.5423 |             95.1069 |
| Nov    | 12 | 232.8333 | 220.0000 |  95.1858 | 104.0000 | 390.0000 | 40.8815 |             83.0662 |
| Dec    | 12 | 261.8333 | 253.5000 | 103.0938 | 118.0000 | 432.0000 | 39.3738 |             93.4123 |

*Highest average season: Jul; lowest: Nov.*

## 5. Trend regression

| Model      |  Slope | Std error |       t | p-value |     R2 | 95% CI (slope)   | Interpretation                            |
| ---------- | -----: | --------: | ------: | ------: | -----: | ---------------- | ----------------------------------------- |
| Linear     | 2.6572 |    0.0923 | 28.7784 | <0.0001 | 0.8536 | [2.4747, 2.8397] | +2.6572 per time unit                     |
| Log-linear | 0.0100 |    0.0003 | 36.0503 | <0.0001 | 0.9015 | [0.0095, 0.0106] | +1.010% per time unit (+12.82% per cycle) |

*Slope p-value tests H0: slope = 0 at alpha = 0.05. Log-linear slope is the continuous growth rate. R2 values on different response scales cannot be compared directly. Serial correlation can distort ordinary slope tests. Trend: upward.*

## 6. Mann-Kendall trend test

| Test                    |    S |       Z | p-value | Kendall tau | Sen slope / time unit | Verdict    |
| ----------------------- | ---: | ------: | ------: | ----------: | --------------------: | ---------- |
| Mann-Kendall            | 8327 | 14.3816 | <0.0001 |      0.8098 |                2.4512 | increasing |
| Seasonal MK (period 12) |  784 | 15.5057 | <0.0001 |      0.9912 |                2.5197 | increasing |

*Non-parametric: needs no normality. The seasonal version ranks values within each season so repeating seasonal swings cannot be mistaken for a trend. Sen slope = median pairwise slope.*

## 7. Autocorrelation function

| Lag |    ACF |    PACF | 95% band | ACF signif. | PACF signif. |
| --: | -----: | ------: | -------: | ----------- | ------------ |
|   1 | 0.9480 |  0.9480 |   0.1633 | yes         | yes          |
|   2 | 0.8756 | -0.2294 |   0.1633 | yes         | yes          |
|   3 | 0.8067 |  0.0381 |   0.1633 | yes         | no           |
|   4 | 0.7526 |  0.0938 |   0.1633 | yes         | no           |
|   5 | 0.7138 |  0.0736 |   0.1633 | yes         | no           |
|   6 | 0.6817 |  0.0077 |   0.1633 | yes         | no           |
|   7 | 0.6629 |  0.1256 |   0.1633 | yes         | no           |
|   8 | 0.6556 |  0.0900 |   0.1633 | yes         | no           |
|   9 | 0.6709 |  0.2325 |   0.1633 | yes         | yes          |
|  10 | 0.7027 |  0.1661 |   0.1633 | yes         | yes          |
|  11 | 0.7432 |  0.1713 |   0.1633 | yes         | yes          |
|  12 | 0.7604 | -0.1354 |   0.1633 | yes         | no           |
|  13 | 0.7127 | -0.5397 |   0.1633 | yes         | yes          |
|  14 | 0.6463 | -0.0266 |   0.1633 | yes         | no           |
|  15 | 0.5859 |  0.0908 |   0.1633 | yes         | no           |
|  16 | 0.5380 |  0.0250 |   0.1633 | yes         | no           |
|  17 | 0.4997 |  0.0325 |   0.1633 | yes         | no           |
|  18 | 0.4687 |  0.0734 |   0.1633 | yes         | no           |
|  19 | 0.4499 |  0.0484 |   0.1633 | yes         | no           |
|  20 | 0.4416 | -0.0455 |   0.1633 | yes         | no           |
|  21 | 0.4572 |  0.0458 |   0.1633 | yes         | no           |
|  22 | 0.4825 | -0.1002 |   0.1633 | yes         | no           |
|  23 | 0.5171 |  0.0524 |   0.1633 | yes         | no           |
|  24 | 0.5322 |  0.0480 |   0.1633 | yes         | no           |

*Slowly decaying ACF suggests a trend; peaks at multiples of the period suggest seasonality.*

## 8. Autocorrelation diagnostics

| Measure                                        | Value                            |
| ---------------------------------------------- | -------------------------------- |
| Ljung-Box Q                                    | 1,606.08                         |
| Ljung-Box p (lags 1-24)                        | <0.0001                          |
| Autocorrelated?                                | yes (H0 of white noise rejected) |
| Lag-1 autocorrelation                          | 0.9480                           |
| Seasonal period (from ACF peak of differences) | 12                               |
| Significance band (+/-)                        | 0.1633                           |

## 9. Decomposition summary

| Measure                  | Value                          |
| ------------------------ | ------------------------------ |
| Model                    | multiplicative (auto-selected) |
| Seasonal period          | 12                             |
| Trend strength (0-1)     | 0.9927                         |
| Seasonal strength (0-1)  | 0.9337                         |
| Residual std dev (ratio) | 0.0334                         |
| Peak season              | Jul (x1.2266)                  |
| Trough season            | Nov (x0.8012)                  |

*Strength = 1 - Var(residual) / Var(component + residual) (Hyndman); values near 1 mean a dominant component.*

## 10. Seasonal indices

| Season | Seasonal index | Effect vs trend % |
| ------ | -------------: | ----------------: |
| Jan    |         0.9102 |           -8.9770 |
| Feb    |         0.8836 |          -11.6375 |
| Mar    |         1.0074 |            0.7366 |
| Apr    |         0.9759 |           -2.4094 |
| May    |         0.9814 |           -1.8622 |
| Jun    |         1.1128 |           11.2776 |
| Jul    |         1.2266 |           22.6556 |
| Aug    |         1.2199 |           21.9911 |
| Sep    |         1.0605 |            6.0492 |
| Oct    |         0.9218 |           -7.8243 |
| Nov    |         0.8012 |          -19.8822 |
| Dec    |         0.8988 |          -10.1176 |

## 11. Stationarity (ADF unit-root test)

| Series                       |   n | Lags | ADF stat | 1% crit | 5% crit | 10% crit | Result @5%       |
| ---------------------------- | --: | ---: | -------: | ------: | ------: | -------: | ---------------- |
| Level                        | 144 |   13 |   0.8154 | -3.4300 | -2.8600 |  -2.5700 | fail to reject   |
| 1st difference               | 143 |   12 |  -2.8293 | -3.4300 | -2.8600 |  -2.5700 | fail to reject   |
| Seasonal difference (lag 12) | 132 |    1 |  -3.3830 | -3.4300 | -2.8600 |  -2.5700 | reject unit root |
| Seasonal + 1st difference    | 131 |    0 | -15.5956 | -3.4300 | -2.8600 |  -2.5700 | reject unit root |

*H0: unit root (non-stationary). Reject H0 when the statistic is below the critical value. Lags chosen by AIC; critical values are asymptotic MacKinnon values. First transformation rejecting a unit root: Seasonal difference (lag 12).*

## 12. Residual anomalies (trend + season removed)

| Time     |  Reading | Expected | Residual | Modified z |
| -------- | -------: | -------: | -------: | ---------: |
| 1951-Mar | 178.0000 | 163.0254 |   1.0919 |     4.0061 |
| 1952-Feb | 180.0000 | 164.5384 |   1.0940 |     4.0966 |
| 1953-Apr | 235.0000 | 217.5457 |   1.0802 |     3.5089 |
| 1960-Mar | 419.0000 | 468.6352 |   0.8941 |    -4.4553 |

*Multiplicative decomposition residuals scored with 0.6745*(r - median)/MAD; flagged when |z| > 3.5. Unlike a raw z-score this ignores normal growth and seasonal peaks. Scored 132 of 144 points (ends lost to the centred average).*

## 13. Longer cycles beyond seasonality

| Season length | Usable points | Cycle length | Peak ACF | Assessment            |
| ------------: | ------------: | -----------: | -------: | --------------------- |
|            12 |           132 |            - |        - | No clear longer cycle |

*After seasonal averaging and linear detrending, look for three repetitions or more. The first local ACF peak at least 0.40 from twice the season length onward must have half-lag ACF at most -0.20. Exploratory rule only.*

## 14. Analyzer results by smoother

| Smoother                    |     Mean |   Median | Sample SD |  Variance |    Range |  Slope | Trend  | Flags |
| --------------------------- | -------: | -------: | --------: | --------: | -------: | -----: | ------ | ----: |
| Moving average (3)          | 280.5000 | 261.6667 |  116.9401 | 13,674.98 | 475.3333 | 2.6795 | upward |     0 |
| Weighted moving average (3) | 281.1948 | 263.0000 |  117.1903 | 13,733.57 | 486.0000 | 2.6760 | upward |     1 |
| Exponential (alpha 0.5)     | 280.3433 | 262.8153 |  115.4978 | 13,339.75 | 465.9299 | 2.6725 | upward |     0 |

*Same 142 dates for each smoother, 1949-Mar to 1960-Dec. Stable means absolute slope at most 0.1 per time unit. Flags count residual modified z-scores above 3.5 in magnitude. A dash means too little history or zero residual MAD. Fewer flags need not mean better forecasts.*

## 15. Model selection on earlier windows

| Rank | Method                             | Fit RMSE | Roughness |     MAE |    RMSE |  MAPE % |     Bias |   Skill |
| ---: | ---------------------------------- | -------: | --------: | ------: | ------: | ------: | -------: | ------: |
|    1 | Holt-Winters multiplicative        |   0.3126 |    0.9971 | 19.3764 | 21.6301 |  4.9888 |   1.3904 |  0.3977 |
|    2 | Combo: Blend HW-add + HW-mult      |   1.4816 |    1.0265 | 18.8837 | 21.6540 |  4.8599 |  -0.0047 |  0.3971 |
|    3 | Holt-Winters additive              |   3.2116 |    1.0588 | 19.0631 | 22.1679 |  4.8951 |  -1.3997 |  0.3827 |
|    4 | Combo: Blend HW-add + Deseas. Holt |   1.4944 |    1.0200 | 22.5499 | 26.1738 |  5.5141 | -10.4410 |  0.2712 |
|    5 | Combo: Deseasonalized Holt         |   1.2341 |    0.9855 | 27.6947 | 32.7054 |  6.5207 | -19.4822 |  0.0893 |
|    6 | Seasonal naive (benchmark)         |   0.0000 |    1.0000 | 33.3611 | 35.9139 |  8.3172 | -33.3611 |  0.0000 |
|    7 | Combo: Deseasonalized EMA          |   0.8845 |    0.9881 | 35.0611 | 41.5067 |  8.3121 | -31.6584 | -0.1557 |
|    8 | MA(12)                             |  44.4120 |    0.0449 | 52.9769 | 71.1395 | 12.3134 | -33.3611 | -0.9808 |
|    9 | Holt (tuned)                       |   0.0430 |    0.9990 | 55.0593 | 74.2218 | 12.6719 | -40.5778 | -1.0667 |
|   10 | Combo: EMA > Holt                  |   0.0430 |    0.9990 | 55.0593 | 74.2218 | 12.6719 | -40.5778 | -1.0667 |
|   11 | EMA (tuned)                        |   0.0000 |    1.0000 | 69.0278 | 91.0322 | 15.6938 | -66.2500 | -1.5347 |
|   12 | MA(3)                              |  25.9811 |    0.6642 | 74.6204 | 95.8666 | 17.1553 | -72.9167 | -1.6693 |
|   13 | Combo: MA(3) > EMA                 |  25.9811 |    0.6642 | 74.6204 | 95.8666 | 17.1553 | -72.9167 | -1.6693 |
|   14 | WMA(3)                             |  17.9445 |    0.7102 | 76.2500 | 97.2615 | 17.5465 | -74.7500 | -1.7082 |

*Back-test: 3 of 3 requested rolling origins x 12-step forecasts (parameters tuned on training data only). Only methods covering every available origin are ranked. Metrics average fold scores. MAPE excludes zero actuals and all-zero folds. Fit RMSE = distance between smoothed and observed series; Roughness = SD of smoothed first differences / SD of observed (lower = smoother). Skill = 1 - RMSE / seasonal-naive RMSE (positive beats the benchmark).*

## 16. Model selection on earlier windows - fitted parameters

| Method                             | Parameters (latest training window)                                            |
| ---------------------------------- | ------------------------------------------------------------------------------ |
| Holt-Winters multiplicative        | HW-mult(a=0.36, b=0.03, g=0.65)                                                |
| Combo: Blend HW-add + HW-mult      | Blend[HW-addi(a=0.38, b=0.02, g=0.93) + HW-mult(a=0.36, b=0.03, g=0.65)]       |
| Holt-Winters additive              | HW-addi(a=0.38, b=0.02, g=0.93)                                                |
| Combo: Blend HW-add + Deseas. Holt | Blend[HW-addi(a=0.38, b=0.02, g=0.93) + Deseason[mult] > Holt(a=0.92, b=0.07)] |
| Combo: Deseasonalized Holt         | Deseason[mult] > Holt(a=0.92, b=0.07)                                          |
| Seasonal naive (benchmark)         | SeasonalNaive(12)                                                              |
| Combo: Deseasonalized EMA          | Deseason[mult] > EMA(a=0.93)                                                   |
| MA(12)                             | MA(12)                                                                         |
| Holt (tuned)                       | Holt(a=1.00, b=0.01)                                                           |
| Combo: EMA > Holt                  | EMA(a=1.00) > Holt(a=1.00, b=0.01)                                             |
| EMA (tuned)                        | EMA(a=1.00)                                                                    |
| MA(3)                              | MA(3)                                                                          |
| Combo: MA(3) > EMA                 | MA(3) > EMA(a=1.00)                                                            |
| WMA(3)                             | WMA(3)                                                                         |

## 17. Selection windows

| Train through | Start    | End      | Selected RMSE | Naive RMSE |
| ------------- | -------- | -------- | ------------: | ---------: |
| 1956-Dec      | 1957-Jan | 1957-Dec |       10.1068 |    41.4749 |
| 1957-Dec      | 1958-Jan | 1958-Dec |       30.4903 |    17.0123 |
| 1958-Dec      | 1959-Jan | 1959-Dec |       24.2931 |    49.2544 |

*Each forecast uses only earlier readings. Selected method: Holt-Winters multiplicative.*

## 18. Reserved test results

| Method                      |     MAE |    RMSE | MAPE % |     Bias |
| --------------------------- | ------: | ------: | -----: | -------: |
| Holt-Winters multiplicative | 11.6131 | 16.8816 | 2.4545 |   8.7008 |
| Seasonal naive              | 47.8333 | 50.7083 | 9.9875 | -47.8333 |

*Selected through 1959-Dec. Tested on 1960-Jan to 1960-Dec. Positive bias means overprediction. MAPE excludes zero actuals.*

## 19. Forecasts on reserved dates

| Date     | Observed | Selected | Seasonal naive |    Error |
| -------- | -------: | -------: | -------------: | -------: |
| 1960-Jan | 417.0000 | 416.4665 |       360.0000 |  -0.5335 |
| 1960-Feb | 391.0000 | 393.8688 |       342.0000 |   2.8688 |
| 1960-Mar | 419.0000 | 462.7349 |       406.0000 |  43.7349 |
| 1960-Apr | 461.0000 | 449.4641 |       396.0000 | -11.5359 |
| 1960-May | 472.0000 | 473.2745 |       420.0000 |   1.2745 |
| 1960-Jun | 535.0000 | 542.3066 |       472.0000 |   7.3066 |
| 1960-Jul | 622.0000 | 627.2244 |       548.0000 |   5.2244 |
| 1960-Aug | 606.0000 | 636.2903 |       559.0000 |  30.2903 |
| 1960-Sep | 508.0000 | 521.1501 |       463.0000 |  13.1501 |
| 1960-Oct | 461.0000 | 455.5960 |       407.0000 |  -5.4040 |
| 1960-Nov | 390.0000 | 399.7131 |       362.0000 |   9.7131 |
| 1960-Dec | 432.0000 | 440.3204 |       405.0000 |   8.3204 |

*Error equals the selected forecast minus the observation.*

## 20. Smoothed series of the best method: Holt-Winters multiplicative

| Time     | Observed | Smoothed | Smoothed - Observed |
| -------- | -------: | -------: | ------------------: |
| 1960-Jan | 417.0000 | 416.7051 |             -0.2949 |
| 1960-Feb | 391.0000 | 391.2665 |              0.2665 |
| 1960-Mar | 419.0000 | 424.5986 |              5.5986 |
| 1960-Apr | 461.0000 | 458.2954 |             -2.7046 |
| 1960-May | 472.0000 | 471.2916 |             -0.7084 |
| 1960-Jun | 535.0000 | 535.1914 |              0.1914 |
| 1960-Jul | 622.0000 | 621.4221 |             -0.5779 |
| 1960-Aug | 606.0000 | 608.5393 |              2.5393 |
| 1960-Sep | 508.0000 | 508.1045 |              0.1045 |
| 1960-Oct | 461.0000 | 459.2190 |             -1.7810 |
| 1960-Nov | 390.0000 | 390.5432 |              0.5432 |
| 1960-Dec | 432.0000 | 432.2000 |              0.2000 |

## 21. Future forecast

| Steps ahead | Time index | Forecast | Month    |
| ----------: | ---------: | -------: | -------- |
|           1 |        145 | 446.6591 | 1961-Jan |
|           2 |        146 | 419.7633 | 1961-Feb |
|           3 |        147 | 467.8529 | 1961-Mar |
|           4 |        148 | 496.4252 | 1961-Apr |
|           5 |        149 | 508.2578 | 1961-May |
|           6 |        150 | 577.3538 | 1961-Jun |
|           7 |        151 | 668.4039 | 1961-Jul |
|           8 |        152 | 660.6168 | 1961-Aug |
|           9 |        153 | 551.6855 | 1961-Sep |
|          10 |        154 | 493.1637 | 1961-Oct |
|          11 |        155 | 420.6029 | 1961-Nov |
|          12 |        156 | 465.7742 | 1961-Dec |

*Holt-Winters multiplicative refitted on all observations. Point estimates only.*
