"""Lightweight time-series analysis for regularly spaced numeric time points."""
from .timeseries import TimeSeries
from .smoothers import BaseSmoother, MovingAverageSmoother, ExponentialSmoother
from .analyzers import BaseAnalyzer, StatisticsAnalyzer, TrendAnalyzer, AnomalyAnalyzer
from .pipeline import AnalysisPipeline, AnalysisResult

__version__ = "0.1.0"
