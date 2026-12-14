"""Input checks shared by data, analysis and smoothing."""
from math import isfinite
from numbers import Real


def finite_number(value):
    """Check whether a value is a finite real number (booleans are rejected)."""
    return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)


def check_period(period):
    """A period counts observations in one seasonal repetition."""
    if type(period) is not int or period < 2:
        raise ValueError("Period must be an integer of at least two.")
    return period
