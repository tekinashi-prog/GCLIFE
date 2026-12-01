"""Regularly spaced numeric observations."""
from dataclasses import dataclass
from math import isfinite, isclose
from numbers import Real


def finite_number(value):
    """Check whether a value is a finite real number (booleans are rejected)."""
    return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)


@dataclass(frozen=True, init=False)
class TimeSeries:
    """Pair immutable numeric readings with regularly spaced numeric times."""
    _values: tuple
    _index: tuple

    def __init__(self, values, index):
        """Copy inputs and check size, numeric type and spacing.

        Args:
            values: the readings, such as daily sales.
            index: the time point of each reading, increasing at a regular interval.

        Raises:
            ValueError: if there are no readings, the lengths differ, any item is
                not a finite number, or the times are not evenly spaced.
        """
        values, index = tuple(values), tuple(index)
        if not values:
            raise ValueError("A series needs at least one reading.")
        if len(values) != len(index):
            raise ValueError("Supply exactly one time for each reading.")
        if not all(finite_number(x) for x in values + index):
            raise ValueError("Readings and time points must be finite numbers.")
        gaps = [b - a for a, b in zip(index, index[1:])]
        if any(g <= 0 or not isclose(g, gaps[0]) for g in gaps):
            raise ValueError("Times must increase at a regular interval.")
        object.__setattr__(self, "_values", values)
        object.__setattr__(self, "_index", index)

    @property
    def values(self):
        """Return the ordered readings."""
        return self._values

    @property
    def index(self):
        """Return the matching time points."""
        return self._index

    def __len__(self):
        """Count observations."""
        return len(self.values)

    def __getitem__(self, position):
        """Read a value by position.

        A single position returns one reading. A slice such as series[1:3]
        returns a tuple of readings, not a new TimeSeries.
        """
        return self.values[position]

    def __iter__(self):
        """Loop over the readings in order."""
        return iter(self.values)

    def __eq__(self, other):
        """Two series are equal when their readings and times match."""
        if not isinstance(other, TimeSeries):
            return NotImplemented
        return self.values == other.values and self.index == other.index

    def __repr__(self):
        """Show the values and their index."""
        return f"TimeSeries(values={self.values!r}, index={self.index!r})"
    
