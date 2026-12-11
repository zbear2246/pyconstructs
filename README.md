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
| `map_err(func)` | Transforms the error inside an `Err` without affecting an `Ok`. |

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

#### Error mapping

The `map_err()` method allows you to transform the error contained in an `Err` without having to manually check the result.

It accepts a function that receives the original error and returns its replacement.

```python
from pyconstructs.pyresult import Err, Ok


result = Err("something went wrong")

mapped = result.map_err(str.upper)

print(mapped)  # Err(error='SOMETHING WENT WRONG')


# Successful results are left unchanged.
result = Ok(42)

mapped = result.map_err(str.upper)

print(mapped)  # Ok(value=42)
```

When called on an `Ok`, `map_err()` returns the original result unchanged. When called on an `Err`, it returns a new `Err` containing the transformed error.

Exceptions raised by the transformation function are allowed to propagate normally.

#### Exception conversion

The `@catches` decorator converts specified exceptions into `Err` values.

Instead of writing a `try/except` block inside every function, you can write the function normally and let the decorator handle the conversion.

```python
from pyconstructs.pyresult import catches


@catches(ValueError)
def parse_integer(value: str) -> int:
    return int(value)


print(parse_integer("123"))  # Ok(value=123)
print(parse_integer("abc"))  # Err(error=ValueError(...))
```

Multiple exception types can also be specified:

```python
@catches(ValueError, TypeError)
def parse_integer(value: str | None) -> int:
    return int(value)
```

Only the specified exception types are caught. Unexpected exceptions continue propagating normally.

The decorator also preserves the original function's parameter and return type information through its generic typing.

#### Optional values

The `from_optional()` helper provides a convenient way to convert an optional value (`T | None`) into a `Result[T, E]`.

Instead of manually checking whether a value is `None`, you can pass it directly to `from_optional()` along with the error you want returned.

```python
from pyconstructs.pyresult import Err, Ok, from_optional


def get_username(user_id: int) -> str | None:
    users = {
        1: "Zach",
        2: "John",
    }

    return users.get(user_id)


result = from_optional(
    get_username(1),
    "User not found",
)

print(result)  # Ok(value='Zach')


result = from_optional(
    get_username(999),
    "User not found",
)

print(result)  # Err(error='User not found')
```

The second argument can be any error value, including an exception instance:

```python
result = from_optional(
    get_username(999),
    LookupError("User not found"),
)
```

The behavior is straightforward:

- If the value is not `None`, it returns `Ok(value)`.
- If the value is `None`, it returns `Err(error)`.

Importantly, `from_optional()` checks specifically for `None`, not truthiness. Values such as `0`, `False`, and empty strings are still valid `Ok` values.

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
  - [x] Immutable result values
  - [x] Result inspection
  - [x] Value unwrapping and fallback methods
  - [x] Error propagation
  - [x] Error mapping
  - [x] Exception conversion
  - [x] Optional value conversion
  - [x] Structural pattern matching

More constructs and ideas will be added as the project grows.

**The long-term goal is to build a collection of useful programming concepts borrowed from different languages, implemented as naturally as possible in Python.**
