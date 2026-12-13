"""Regularly spaced numeric observations."""
import csv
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
        if isinstance(label_columns, str):
            label_columns = (label_columns,)
        values, index, labels = [], [], []
        with open(path, newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle, delimiter=delimiter)
            for column in (value_column, index_column, *label_columns):
                if column is not None and column not in (reader.fieldnames or []):
                    raise ValueError(f"Column {column!r} not found in {path}.")
            for number, row in enumerate(reader, 1):
                values.append(float(row[value_column]))
                index.append(float(row[index_column]) if index_column else number)
                labels.append("-".join(row[c].strip() for c in label_columns))
        return cls(values, index, labels if label_columns else None)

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

    def __repr__(self):
        """Show the values and their index."""
        return f"TimeSeries(values={self.values!r}, index={self.index!r})"
    
    
