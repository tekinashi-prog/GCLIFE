"""Methods for smoothing regularly spaced readings."""
from abc import ABC, abstractmethod
from statistics import mean
from .timeseries import TimeSeries, finite_number


class BaseSmoother(ABC):
    """Define the interface for all smoothers."""

    @abstractmethod
    def smooth(self, series):
        """Return a new series of smoothed readings."""


class MovingAverageSmoother(BaseSmoother):
    """Average consecutive full windows."""

    def __init__(self, window=3):
        """Choose a positive whole-number window."""
        if type(window) is not int or window < 1:
            raise ValueError("Window must be a positive integer.")
        self._window = window

    @property
    def window(self):
        """Return the number of observations per window."""
        return self._window

    def smooth(self, series):
        """Place each average at its window's last time point."""
        if self.window > len(series):
            raise ValueError("Window exceeds the number of observations.")
        values = [mean(series.values[end-self.window:end])
                  for end in range(self.window, len(series) + 1)]
        return TimeSeries(values, series.index[self.window-1:])


class ExponentialSmoother(BaseSmoother):
    """Blend each new reading with the previous smoothed value."""

    def __init__(self, alpha=0.5):
        """Choose a weight greater than zero and at most one."""
        if not finite_number(alpha) or not 0 < alpha <= 1:
            raise ValueError("Alpha must be in (0, 1].")
        self._alpha = alpha

    @property
    def alpha(self):
        """Return the weight on the newest reading."""
        return self._alpha

    def smooth(self, series):
        """Start with the first reading and preserve all time points."""
        values = [series[0]]
        for current in series.values[1:]:
            values.append(self.alpha * current + (1-self.alpha) * values[-1])
        return TimeSeries(values, series.index)
