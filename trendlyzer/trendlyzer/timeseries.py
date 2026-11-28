"""Regularly spaced numeric observations."""
from dataclasses import dataclass
from math import isfinite, isclose


def finite_number(value):
    """Check whether a value is a finite real int or float."""
    return type(value) in (int, float) and isfinite(value)


@dataclass(frozen=True, init=False)
class TimeSeries:
    """Pair immutable numeric readings with regularly spaced numeric times."""
    _values: tuple
    _index: tuple

    def __init__(self, values, index):
        """Copy inputs and check size, numeric type and spacing."""
        values, index = tuple(values), tuple(index)
        if not values or len(values) != len(index):
            raise ValueError("Supply one time for each reading and at least one reading.")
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
        """Read a value by position."""
        return self.values[position]

    def __repr__(self):
        """Show the values and their index."""
        return f"TimeSeries(values={self.values!r}, index={self.index!r})"
