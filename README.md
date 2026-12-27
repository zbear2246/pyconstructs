# pyconstructs

**Stealing concepts from other programming languages and doing my best to bring them to Python.**

`pyconstructs` is an experimental collection of programming constructs, tools, and ideas inspired by other programming languages.

The goal is to take ideas I like from other languages and implement them using Python's own syntax, type system, and features.

Rather than trying to make Python behave exactly like another language, each construct is adapted to work naturally within Python.

The collection is not limited to any particular language or programming paradigm. More languages and concepts may find their way into the project as it develops.

## Current Constructs

### Rust-inspired

#### `Result`

Inspired by Rust's [`Result`](https://doc.rust-lang.org/std/result/enum.Result.html) enum.

`Result[T, E]` represents an operation that can either succeed or fail.

It provides two variants:

- `Ok[T]` — Represents success and contains the resulting value.
- `Err[E]` — Represents failure and contains the error.

`Result` makes possible failures explicit in a function's return type, reducing the need for repetitive exception handling.

```python
from pyconstructs.pyresult import Err, Ok, Result


def parse_number(value: str) -> Result[int, ValueError]:
    if not value.isdecimal():
        return Err(ValueError("Invalid number"))

    return Ok(int(value))


result = parse_number("42")

match result:
    case Ok(value):
        print(value)  # 42

    case Err(error):
        print(error)
```

`Result` also provides operations for transforming values, chaining fallible operations, providing fallback values, and propagating errors.

#### `@propagates`

Inspired by Rust's `?` operator. The decorator passes your function a `Try[E]` as its first argument. Calling it gives you the `Ok` value, or returns the `Err` from your function early.

```python
from pyconstructs.pyresult import Err, Ok, Result, Try, propagates


def parse_number(value: str) -> Result[int, str]:
    if not value.isdecimal():
        return Err("Invalid number")

    return Ok(int(value))


@propagates
def add(q: Try[str], a: str, b: str) -> Result[int, str]:
    return Ok(q(parse_number(a)) + q(parse_number(b)))


print(add("2", "3"))  # Ok(value=5)
print(add("2", "x"))  # Err(error='Invalid number')
```

Callers don't pass `q`. Type checkers flag any `Result` whose error type doesn't match `Try[E]`.

> **Deprecated:** `.propagate()` and `@handles_propagate` still work, but use `@propagates` for new code.

See the [API Reference](docs/API.md) for available methods, decorators, helpers, and detailed usage examples.

---

## Getting Started

**Requirements**

- Python 3.14 or newer.
- [uv](https://docs.astral.sh/uv/) for project and dependency management.

### Installing from GitHub

```bash
uv add git+https://github.com/zbear2246/pyconstructs
```

### Development

Clone the repository:

```bash
git clone https://github.com/zbear2246/pyconstructs.git
cd pyconstructs
```

Install development dependencies:

```bash
uv sync
```

Run Pyright:

```bash
uv run pyright
```

---

## Documentation

- [API Reference](docs/API.md) — Public API, signatures, behavior, and usage examples.
- [llms.txt](llms.txt) — Entry point for AI assistants and coding agents.

---

## Project Status

`pyconstructs` is experimental and actively being developed.

Currently implemented:

- [x] Rust-inspired `Result`
  - [x] `Ok` and `Err` variants
  - [x] Result inspection
  - [x] Value extraction and fallbacks
  - [x] Type-checked error propagation
  - [x] Value and error transformation
  - [x] Chaining fallible operations
  - [x] Exception conversion
  - [x] Optional value conversion
  - [x] Structural pattern matching

More constructs and ideas will be added as the project grows.
