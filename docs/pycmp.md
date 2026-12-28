# pyconstructs.pycmp

Comparison-related constructs inspired by Rust's `std::cmp` module.

## Imports

```python
from pyconstructs.pycmp import Ordering, compare
```

---

## Ordering

### `Ordering`

An enumeration representing the result of a comparison between two values.

It provides three possible outcomes:

| Member | Meaning |
|---|---|
| `Ordering.LESS` | The first value is less than the second. |
| `Ordering.EQUAL` | Both values are equal. |
| `Ordering.GREATER` | The first value is greater than the second. |

Example:

```python
result = Ordering.LESS

if result is Ordering.LESS:
    print("The first value is smaller.")
```

### Structural Pattern Matching

`Ordering` supports Python's structural pattern matching.

```python
match compare(10, 20):
    case Ordering.LESS:
        print("Less")

    case Ordering.EQUAL:
        print("Equal")

    case Ordering.GREATER:
        print("Greater")

    case None:
        print("Unordered")
```

---

## Functions

### `compare(a: int | float, b: int | float) -> Ordering | None`

Compares two numeric values and returns their ordering.

Parameters:

- `a`: The first value.
- `b`: The second value.

Returns:

- `Ordering.LESS` if `a` is less than `b`.
- `Ordering.EQUAL` if `a` is equal to `b`.
- `Ordering.GREATER` if `a` is greater than `b`.
- `None` if the values cannot be ordered.

Example:

```python
compare(10, 20)  # Ordering.LESS
compare(20, 20)  # Ordering.EQUAL
compare(30, 20)  # Ordering.GREATER
```

Both integers and floating-point numbers are supported.

Boolean values are also accepted at runtime because `bool` is a subclass of `int` in Python.

```python
compare(False, True)   # Ordering.LESS
compare(True, True)    # Ordering.EQUAL
compare(True, False)   # Ordering.GREATER
```

### Runtime Validation

The function validates its inputs at runtime using `isinstance()`.

Accepted values are instances of `int` or `float`, including their subclasses.

Values outside these types are rejected with `TypeError`.

---

## Unordered Comparisons

Some values cannot be meaningfully ordered against other values.

Floating-point NaN (Not a Number) is one example.

NaN has unusual comparison behavior:

```python
nan = float("nan")

nan < 10   # False
nan > 10   # False
nan == 10  # False
nan == nan # False
```

Since none of the normal comparison relationships apply, `compare()` returns `None` whenever either operand is NaN.

```python
nan = float("nan")

compare(nan, 10)  # None
compare(10, nan)  # None
compare(nan, nan) # None
```

`None` represents an unordered comparison, not an error.

This is different from `Ordering.EQUAL`, which specifically represents two equal values.
