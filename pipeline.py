"""Analysis results and orchestration."""
from dataclasses import asdict, dataclass, field
from .report import Report, Table


@dataclass
class AnalysisResult:
    """Represent one output with a label, main value, details and report tables."""
    label: str
    value: object
    details: dict
    tables: list = field(default_factory=list)

    def to_dict(self):
        """Return an independent dictionary for reporting."""
        return asdict(self)


def _fallback_tables(result):
    """Build simple tables for results that did not supply their own."""
    scalars = [[k, v] for k, v in result.details.items()
               if not isinstance(v, (list, tuple, dict))]
    tables = [Table(result.label, ["Item", "Value"], [["main value", result.value]] + scalars)]
    for key, v in result.details.items():
        if isinstance(v, list) and v and isinstance(v[0], dict):
            tables.append(Table(f"{result.label}: {key}", list(v[0]), [list(r.values()) for r in v]))
    return tables


def smoothed_table(series, smoothed, last=12, title="Smoothed series (latest points)"):
    """Table comparing observed and smoothed values for the last few points."""
    obs = dict(zip(series.index, series.values))
    pos = {t: i for i, t in enumerate(series.index)}
    keep = list(zip(smoothed.index, smoothed.values))[-last:]
    rows = [[series.label(pos[t]), obs[t], v, v - obs[t]] for t, v in keep]
    return Table(title, ["Time", "Observed", "Smoothed", "Smoothed - Observed"], rows)


class AnalysisPipeline:
    """Hold a series, analyzers and an optional smoother."""

    def __init__(self, series, analyzers, smoother=None):
        """Store the components for repeated runs."""
        self._series = series
        self._analyzers = tuple(analyzers)
        self._smoother = smoother

    def run(self):
        """Analyze original readings and optionally append a smoothing result."""
        results = [analyzer.analyze(self._series) for analyzer in self._analyzers]
        if self._smoother is not None:
            smoothed = self._smoother.smooth(self._series)
            results.append(AnalysisResult(
                "Smoothed", smoothed.values, {"index": smoothed.index},
                [smoothed_table(self._series, smoothed,
                                title=f"Smoothed series: {self._smoother.describe()}")]))
        return results

    def summary(self):
        """Run the pipeline and format one line per result."""
        return "\n".join(f"{r.label}: {r.value} | {r.details}" for r in self.run())

    def report(self, title="Time series analysis report", meta=()):
        """Run the pipeline and return a Report with one or more tables per analysis."""
        s = self._series
        info = [f"Observations: {len(s)}  |  Span: {s.label(0)} to {s.label(len(s) - 1)}  |  "
                f"Step: {s.step:g}"]
        report = Report(title, info + list(meta))
        for result in self.run():
            report.add(*(result.tables or _fallback_tables(result)))
        return report
