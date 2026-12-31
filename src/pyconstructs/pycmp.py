from enum import Enum, auto


class Ordering(Enum):
    LESS = auto()
    EQUAL = auto()
    GREATER = auto()


def compare(a: int | float, b: int | float) -> Ordering | None:
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):  # type: ignore[reportUnnecessaryIsInstance]
        raise TypeError("Input values must be numbers.")

    if a < b:
        return Ordering.LESS
    elif a > b:
        return Ordering.GREATER
    elif a == b:
        return Ordering.EQUAL
    else:
        return None


__all__ = ["compare", "Ordering"]
