"""Calendar conversions and numeric checks shared by Trendlyzer modules."""
from math import isfinite
from numbers import Real


MONTHS = tuple("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())


def month_number(year, month):
    """Translate an English month abbreviation or 1-based month to an ordinal."""
    y = int(year)
    m = int(month) if month.isdigit() else MONTHS.index(month.title()) + 1
    if not 1 <= m <= 12 or not 1 <= y <= 9999:
        raise ValueError("Invalid calendar month.")
    return y * 12 + m - 1


def month_label(ordinal):
    """Format a zero-based month ordinal as YYYY-Mon."""
    year, month = divmod(ordinal, 12)
    return f"{year:04d}-{MONTHS[month]}"


def finite_number(value):
    """Check whether a value is a finite real number (booleans are rejected)."""
    return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)
