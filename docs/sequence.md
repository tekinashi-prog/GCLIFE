# Demo sequence

```mermaid
sequenceDiagram
    participant D as Demo
    participant T as TimeSeries
    participant P as AnalysisPipeline
    participant M as Smoothers
    participant A as Analyzers
    D->>T: Load monthly CSV
    T-->>D: Validated series
    D->>P: Create pipeline with period 12
    D->>P: Request report
    loop Each smoother
        P->>M: Smooth original series
        M-->>P: Dated values
    end
    P->>P: Align shared dates
    P->>A: Run five analyses on original series
    A-->>P: Results
    loop Each aligned series
        P->>A: Measure statistics, trend and flags
        A-->>P: Eight measures
    end
    P->>P: Write HTML and five CSV tables
    P-->>D: Report path
```
