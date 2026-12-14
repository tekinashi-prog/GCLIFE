"""Trailing averages stamped at the last observation in each window."""
from abc import ABC, abstractmethod
from math import fsum
from .cleaning import TimeSeries
from .utils import finite_number


class BaseSmoother(ABC):
    """Every smoother returns a new series and leaves its input intact."""

    @abstractmethod
    def smooth(self, series):
        """Transform readings while keeping their dates."""


class MovingAverageSmoother(BaseSmoother):
    """Give each observation in the window equal weight."""

    def __init__(self, window=3):
        if type(window) is not int or window < 1:
            raise ValueError("Window must be a positive integer.")
        self._window = window

    @property
    def window(self):
        return self._window

    def _average(self, values):
        return fsum(values) / self.window

    def smooth(self, series):
        """Drop leading dates without a full window."""
        if self.window > len(series):
            raise ValueError("Window exceeds the number of observations.")
        dates = series.slice(self.window - 1)
        readings = [self._average(series[i-self.window:i])
                    for i in range(self.window, len(series)+1)]
        return TimeSeries(readings, dates.index, dates.labels)


class WeightedMovingAverageSmoother(MovingAverageSmoother):
    """Use weights 1 through window, from oldest to newest."""

    def _average(self, values):
        total = self.window * (self.window + 1) / 2
        return fsum((i / total) * x for i, x in enumerate(values, 1))


class ExponentialSmoother(BaseSmoother):
    """Blend the current observation with the previous smooth value."""

    def __init__(self, alpha=0.5):
        if not finite_number(alpha) or not 0 < alpha <= 1:
            raise ValueError("Alpha must be in (0, 1].")
        self._alpha = alpha

    @property
    def alpha(self):
        return self._alpha

    def smooth(self, series):
        """Initialize with the first observation."""
        values = [series[0]]
        for x in series[1:]:
            values.append(self.alpha*x + (1-self.alpha)*values[-1])
        return TimeSeries(values, series.index, series.labels)
