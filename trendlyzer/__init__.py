"""Trendlyzer: descriptive analysis of regularly spaced observations."""
from .cleaning import TimeSeries
from .analyzers import (BaseAnalyzer, StatisticsAnalyzer, TrendAnalyzer,
                        PatternAnalyzer, StationarityAnalyzer, AnomalyAnalyzer)
from .smoothers import (BaseSmoother, MovingAverageSmoother,
                        WeightedMovingAverageSmoother, ExponentialSmoother)
from .pipeline import AnalysisPipeline

__version__ = "0.6.0"
