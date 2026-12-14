# Sequence diagram


```mermaid
sequenceDiagram
    participant D as Demo
    participant T as TimeSeries
    participant R as full_report
    participant F as ForecastStudy
    participant M as Smoothers
    D->>T: Load monthly CSV
    T-->>D: Validated series
    D->>R: Set period and reserve final year
    R->>F: Run forecast study
    loop Each earlier window
        F->>M: Fit on past observations
        M-->>F: Predict the next year
    end
    F->>M: Forecast reserved year with winner and baseline
    M-->>F: Predictions
    F-->>R: Ranking and test errors
    R->>M: Refit winner using full history
    M-->>R: Future estimates
    R-->>D: Report ready for export
```


Trendlyzer monthly demonstration

1. demo.py loads data/flights.csv through TimeSeries.from_monthly_csv.
2. TimeSeries checks for missing or repeated months and validates the readings.
3. full_report runs descriptive analyzers on all observations. Those summaries do not enter model selection.
4. compare_profiles measures three smoothers on 142 shared dates.
5. ForecastStudy reserves 1960. Each method forecasts 1957, 1958 and 1959 from earlier observations.
6. The method with the lowest average yearly RMSE competes with a seasonal benchmark on 1960.
7. The winner refits on all observations to project twelve months of 1961.
8. Report writes plain text, Markdown, CSV, HTML and two SVG charts to outputs.
