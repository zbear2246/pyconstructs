# pyconstructs

**Stealing concepts from other programming languages and doing my best to bring them to Python.**

`pyconstructs` is an experimental collection of programming constructs inspired by features and patterns found in other languages.

The goal is to take ideas I like from other languages and recreate them using Python's own syntax, type system, and features rather than trying to make Python behave exactly like those languages.

Currently, all implemented constructs are inspired by **Rust**. More languages and concepts may find their way into the project as it develops.

## Current Constructs

### `Result`

Inspired by Rust's [`Result`](https://doc.rust-lang.org/std/result/enum.Result.html) enum.

`Result[T, E]` represents an operation that can either succeed or fail. Instead of relying entirely on exceptions, functions can explicitly return one of two variants:

- `Ok[T]` — Represents success and contains the resulting value.
- `Err[E]` — Represents failure and contains the error.

Both variants are immutable dataclasses.

```python
from pyconstructs.pyresult import Err, Ok, Result


def parse_number(value: str) -> Result[int, str]:
    if not value.isdecimal():
        return Err("Invalid number")

    return Ok(int(value))


result = parse_number("42")

if result.is_ok():
    print(result.unwrap())  # 42
else:
    print(result.error)
```

#### Available methods

| Method | Description |
|---|---|
| `is_ok()` | Checks whether the result is an `Ok`. |
| `is_err()` | Checks whether the result is an `Err`. |
| `unwrap()` | Returns the success value or raises `UnwrapError`. |
| `expect(message)` | Like `unwrap()`, but raises `UnwrapError` with a custom message. |
| `unwrap_or(default)` | Returns the success value or a fallback value. |
| `unwrap_or_else(func)` | Returns the success value or computes a fallback using the error. |
| `propagate()` | Returns the success value or propagates the error. |

#### Error propagation

Rust's `?` operator provides a convenient way to propagate errors without manually checking and returning every intermediate `Err`.

Python doesn't have an equivalent operator, so `pyconstructs` uses `PropagateError` and the `@handles_propagate` decorator to provide similar behavior.

```python
from pyconstructs.pyresult import (
    Err,
    Ok,
    Result,
    handles_propagate,
)


def parse_number(value: str) -> Result[int, str]:
    if not value.isdecimal():
        return Err("Invalid number")

    return Ok(int(value))


@handles_propagate
def parse_and_double(value: str) -> Result[int, str]:
    number = parse_number(value).propagate()

    return Ok(number * 2)


print(parse_and_double("21"))     # Ok(value=42)
print(parse_and_double("hello"))  # Err(error='Invalid number')
```

`propagate()` returns the value inside an `Ok` or raises `PropagateError` containing the original error.

`@handles_propagate` catches that exception and converts it back into an `Err`. Other exceptions are allowed to propagate normally.

#### Exception conversion

The `@catches` decorator converts specified exceptions into `Err` values.

```python
from pyconstructs.pyresult import catches


@catches(ValueError)
def parse_integer(value: str) -> int:
    return int(value)


print(parse_integer("123"))  # Ok(value=123)
print(parse_integer("abc"))  # Err(error=ValueError(...))
```

Only the specified exception types are caught. Unexpected exceptions continue propagating normally.

## Project Philosophy

The idea is simple: other languages have interesting features, and Python doesn't necessarily need to reinvent those ideas to benefit from them.

Some principles guiding the project:

- **Python first:** Adapt concepts to Python instead of forcing foreign syntax or behavior into it.
- **Type safety:** Make use of Python's type system, generics, and static analysis.
- **Simplicity:** Keep implementations understandable and avoid unnecessary complexity.
- **Practicality:** Focus on constructs that could actually be useful in Python projects.
- **Experimentation:** Explore different approaches and learn how other languages solve common programming problems.

## Development

Requires **Python 3.14 or newer**.

The project uses [uv](https://docs.astral.sh/uv/) for dependency and project management.

Clone the repository and install development dependencies:

```bash
git clone https://github.com/zbear2246/pyconstructs.git
cd pyconstructs
uv sync
```

Run the test suite:

```bash
uv run pytest
```

## Project Status

`pyconstructs` is an experimental project and is actively being developed.

Currently implemented:

- [x] Rust-inspired `Result`
  - [x] `Ok` and `Err` variants
  - [x] Result inspection
  - [x] Value unwrapping and fallback methods
  - [x] Error propagation
  - [x] Exception conversion

More constructs and ideas will be added as the project grows.

**The long-term goal is to build a collection of useful programming concepts borrowed from different languages, implemented as naturally as possible in Python.**
