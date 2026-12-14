"""Read numeric CSV data and normalize calendar labels without filling gaps."""
import csv
from math import isfinite

from .utils import month_label, month_number


def read_csv(path, value_column, index_column=None, label_columns=(), delimiter=","):
    """Read validated values, numeric times and optional labels in input order."""
    if isinstance(label_columns, str):
        label_columns = (label_columns,)
    values, index, labels = [], [], []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        if len(set(reader.fieldnames or [])) != len(reader.fieldnames or []):
            raise ValueError("Duplicate CSV headers. Give each column a unique name.")
        for column in (value_column, index_column, *label_columns):
            if column is not None and column not in (reader.fieldnames or []):
                raise ValueError(f"Column {column!r} not found in {path}.")
        for number, row in enumerate(reader, 1):
            if None in row or None in row.values():
                raise ValueError(f"CSV line {reader.line_num} has the wrong number of fields.")
            for column, target in ((value_column, values), (index_column, index)):
                if column is None:
                    target.append(number)
                    continue
                try:
                    value = float(row[column])
                    if not isfinite(value):
                        raise ValueError
                except ValueError:
                    raise ValueError(f"CSV line {reader.line_num}, column {column!r}: "
                                     "expected a finite number.") from None
                target.append(value)
            labels.append("-".join(row[c].strip() for c in label_columns))
    return values, index, labels if label_columns else None


def normalize_months(raw_labels):
    """Return YYYY-Mon labels in order, rejecting missing and duplicate months."""
    labels = []
    for i, label in enumerate(raw_labels):
        try:
            current = month_number(*label.split("-", 1))
        except (TypeError, ValueError):
            raise ValueError(f"Invalid month on data row {i + 1}: {label!r}.") from None
        if i and current != previous + 1:
            raise ValueError(f"Expected {month_label(previous + 1)} after {labels[-1]}, got {label}.")
        labels.append(month_label(current))
        previous = current
    return labels
