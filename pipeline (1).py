"""Analysis results and orchestration."""
from dataclasses import asdict, dataclass


@dataclass
class AnalysisResult:
    """Represent one output with a label, main value and supporting details."""
    label: str
    value: object
    details: dict

    def to_dict(self):
        """Return an independent dictionary for reporting."""
        return asdict(self)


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
            results.append(AnalysisResult("Smoothed", smoothed.values,
                                          {"index": smoothed.index}))
        return results

    def summary(self):
        """Run the pipeline and format one line per result."""
        return "\n".join(f"{r.label}: {r.value} | {r.details}" for r in self.run())
