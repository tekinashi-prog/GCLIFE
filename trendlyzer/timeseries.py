"""Regularly spaced numeric observations."""
from dataclasses import dataclass
from math import isclose

from .cleaning import normalize_months, read_csv
from .utils import MONTHS, finite_number, month_label, month_number as _month_number


@dataclass(frozen=True, init=False)
class TimeSeries:
    """Pair immutable numeric readings with regularly spaced numeric times."""
    _values: tuple
    _index: tuple
    _labels: object

    def __init__(self, values, index, labels=None):
        """Copy inputs and check size, numeric type and spacing.

        Args:
            values: the readings, such as daily sales.
            index: the time point of each reading, increasing at a regular interval.
            labels: optional human-readable name of each time point (for example
                "1949-Jan"); used only in reports and never in calculations.

        Raises:
            ValueError: if there are no readings, the lengths differ, any item is
                not a finite number, or the times are not evenly spaced.
        """
        values, index = tuple(values), tuple(index)
        labels = None if labels is None else tuple(str(x) for x in labels)
        if labels is not None and len(labels) != len(values):
            raise ValueError("Supply exactly one label for each reading.")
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
        object.__setattr__(self, "_labels", labels)

    @classmethod
    def from_csv(cls, path, value_column, index_column=None, label_columns=(), delimiter=","):
        """Load a series from a CSV file whose rows are already in time order.

        Args:
            path: CSV file with a header row.
            value_column: column holding the readings (for example "passengers").
            index_column: numeric time column; defaults to 1, 2, 3, ...
            label_columns: columns joined with "-" to label each row, such as
                ("year", "month") giving "1949-Jan".
            delimiter: field separator.
        """
        return cls(*read_csv(path, value_column, index_column, label_columns, delimiter))

    @classmethod
    def from_monthly_csv(cls, path, value_column, year="year", month="month"):
        """Load consecutive calendar months, rejecting gaps, duplicates and reversals."""
        values, index, labels = read_csv(path, value_column, label_columns=(year, month))
        return cls(values, index, normalize_months(labels))

    def first_month(self):
        """Return the first ordinal for consecutive YYYY-Mon labels, otherwise None."""
        if not self.labels:
            return None
        try:
            start = _month_number(*self.labels[0].split("-", 1))
        except (ValueError, TypeError):
            return None
        return start if all(month_label(start+i) == v for i, v in enumerate(self.labels)) else None

    @property
    def values(self):
        """Return the ordered readings."""
        return self._values

    @property
    def index(self):
        """Return the matching time points."""
        return self._index

    @property
    def labels(self):
        """Return the optional time-point names, or None."""
        return self._labels

    @property
    def step(self):
        """Return the spacing between time points (1 for a single reading)."""
        return self.index[1] - self.index[0] if len(self) > 1 else 1

    def label(self, position):
        """Return the label at a position, falling back to the numeric time."""
        if self._labels is not None:
            return self._labels[position]
        t = self.index[position]
        return str(int(t)) if float(t).is_integer() else f"{t:g}"

    def slice(self, start=None, stop=None):
        """Return a new TimeSeries for positions start:stop (labels preserved)."""
        sl = slice(start, stop)
        return TimeSeries(self.values[sl], self.index[sl],
                          None if self._labels is None else self._labels[sl])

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

    def __hash__(self):
        """Match equality, which ignores display labels."""
        return hash((self.values, self.index))

    def __repr__(self):
        """Show the values and their index."""
        return f"TimeSeries(values={self.values!r}, index={self.index!r})"
    
