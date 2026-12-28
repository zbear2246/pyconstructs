# API Reference

The pyconstructs API is organized into modules, with each module documenting a particular family of constructs.

## Modules

### [pyresult](pyresult.md)

Rust-inspired error handling.

- `Result[T, E]`
- `Ok[T]`
- `Err[E]`
- `Try[E]`
- `@propagates`
- `@handles_propagate` (deprecated)
- `@catches`
- `from_optional()`

### [pycollections](pycollections.md)

Collection-related data structures.

- `NonEmpty[T]`

### [pycmp](pycmp.md)

Comparison-related constructs inspired by Rust's `std::cmp`.

- `Ordering`
- `compare()`

## Importing

The package exposes its modules:

```python
from pyconstructs import pyresult, pycollections, pycmp
```

Individual constructs can be imported directly from their respective modules:

```python
from pyconstructs.pyresult import Result, Ok, Err
from pyconstructs.pycollections import NonEmpty
from pyconstructs.pycmp import Ordering, compare
```
