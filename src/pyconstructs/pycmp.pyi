"""Comparison-related constructs inspired by other programming languages.

Provides an Ordering enumeration and utilities for comparing values.
"""

from enum import Enum

class Ordering(Enum):
    """Represents the ordering relationship between two values.

    Members:
        LESS: The first value is less than the second.
        EQUAL: Both values are equal.
        GREATER: The first value is greater than the second.
    """

    LESS = ...
    EQUAL = ...
    GREATER = ...

def compare(a: int | float, b: int | float) -> Ordering | None:
    """Compare two numeric values and return their ordering.

    Args:
        a: The first value.
        b: The second value.

    Returns:
        Ordering.LESS: If a is less than b.
        Ordering.EQUAL: If a is equal to b.
        Ordering.GREATER: If a is greater than b.
        None: If the values cannot be ordered, such as when either
            value is NaN.

    Raises:
        TypeError: If either value is not an int or float.

    Notes:
        Boolean values are accepted because bool is a subclass of int.
    """
    ...

__all__ = ["compare", "Ordering"]
