# pyconstructs.pyresult

A generic `Result` implementation for Python.

## Imports

```python
from pyconstructs.pyresult import (
    Result,
    Ok,
    Err,
    Try,
    propagates,
    handles_propagate,  # deprecated
    catches,
    from_optional,
)
```

These are the names explicitly exported by the module.

---

## Result

### `Result[T, E]`

```python
type Result[T, E] = Ok[T] | Err[E]
```

A generic type alias representing either a successful value or an error.

Type parameters:

- `T`: Type of the successful value.
- `E`: Type of the error value.

`Result` is a type alias, not a class to instantiate directly.

Use `Ok` and `Err` to construct results.

The error type can be any Python type. It does not have to be an exception.

### `Ok[T]`

```python
@dataclass(frozen=True)
class Ok[T]:
    value: T
```

Represents a successful operation.

Attributes:

- `value`: The value produced by the operation.

Example:

```python
result: Result[int, ValueError] = Ok(42)
```

### `Err[E]`

```python
@dataclass(frozen=True, init=False)
class Err[E]:
    error: E
```

Represents an unsuccessful operation.

Attributes:

- `error`: The value describing the failure.

The error can be a string, exception instance, custom error object, or another appropriate type.

Example:

```python
result: Result[int, ValueError] = Err(
    ValueError("Invalid number")
)
```

Both variants are frozen dataclasses. Their immutability is shallow; objects stored inside them are not necessarily immutable.

---

# Result Methods

All methods below are available on both `Ok` and `Err`.

## Inspection

### `is_ok() -> bool`

Returns `True` if the result is an `Ok`, otherwise `False`.

### `is_err() -> bool`

Returns `True` if the result is an `Err`, otherwise `False`.

These methods provide boolean inspection. They do not provide static type narrowing.

For type narrowing, use `isinstance()` or structural pattern matching.

Example:

```python
match result:
    case Ok(value):
        print(value)

    case Err(error):
        print(error)
```

## Value Extraction

### `unwrap() -> T`

Returns the successful value.

Raises `UnwrapError` when called on an `Err`.

This is intended for situations where the programmer expects the result to be successful and wants execution to fail if that assumption is incorrect.

### `expect(message: str) -> T`

Like `unwrap()`, but allows the caller to provide a custom failure message.

Raises `UnwrapError` when called on an `Err`.

The supplied message is used as the exception message.

### `unwrap_or(default: U) -> T | U`

Returns the successful value or a fallback value.

Behavior:

- `Ok`: Returns the contained value.
- `Err`: Returns `default`.

The fallback is evaluated before the method is called.

Example:

```python
result: Result[int, str] = Err("Invalid number")

value = result.unwrap_or(0)
# 0
```

### `unwrap_or_else(func: Callable[[E], U]) -> T | U`

Returns the successful value or computes a fallback using the error.

Behavior:

- `Ok`: Returns the contained value without calling `func`.
- `Err`: Calls `func` with the contained error and returns its result.

Unlike `unwrap_or()`, the fallback is evaluated only when necessary.

Example:

```python
result: Result[int, str] = Err("Invalid input")

value = result.unwrap_or_else(
    lambda error: f"Default caused by: {error}"
)
```

## Transformation

### `map(func: Callable[[T], O]) -> Result[O, E]`

Transforms the successful value while preserving errors.

Behavior:

- `Ok`: Calls `func` with the contained value and returns a new `Ok` containing the transformed value.
- `Err`: Returns the existing `Err` unchanged.

The callback returns the transformed value, not another `Result`.

Use `map()` when an operation transforms a successful value but does not introduce another `Result`.

Example:

```python
result: Result[int, ValueError] = Ok(5)

doubled = result.map(lambda value: value * 2)
# Ok(value=10)
```

Exceptions raised by the callback propagate normally.

### `map_err(func: Callable[[E], F]) -> Result[T, F]`

Transforms the error while preserving successful values.

Behavior:

- `Ok`: Returns the existing `Ok` unchanged.
- `Err`: Calls `func` with the contained error and returns a new `Err` containing the transformed error.

Use `map_err()` when an error needs to be converted into another error representation.

Example:

```python
result: Result[int, ValueError] = Err(
    ValueError("Invalid number")
)

mapped = result.map_err(str)
# Err(error="Invalid number")
```

Exceptions raised by the callback propagate normally.

### `and_then(func: Callable[[T], Result[O, F]]) -> Result[O, E | F]`

Chains another operation that returns a `Result`.

Behavior:

- `Ok`: Calls `func` with the contained value and returns the callback's `Result`.
- `Err`: Returns the existing `Err` unchanged.

Unlike `map()`, the callback must return another `Result`.

The resulting error type is `E | F`, because either operation may produce an error.

Use `and_then()` when chaining operations that can independently fail.

This avoids nested results such as:

`Result[Result[T, F], E]`

Example:

```python
def require_positive(
    value: int,
) -> Result[int, ValueError]:

    if value <= 0:
        return Err(ValueError("Value must be positive"))

    return Ok(value)


result = parse_integer("42").and_then(require_positive)
```

Exceptions raised by the callback propagate normally.

## Error Propagation

### `propagate() -> T` (deprecated)

Returns the successful value.

When called on an `Err`, raises an internal `PropagateError` containing the error.

When used inside a function decorated with `@handles_propagate`, that error is caught and converted back into an `Err`.

This method does not provide type-checked error propagation.

Use `q(result)` inside a `@propagates` function instead.

---

# Decorators

## `propagates`

```python
def propagates[**P, T, E](
    func: Callable[Concatenate[Try[E], P], Result[T, E]],
) -> Callable[P, Result[T, E]]:
    ...
```

Enables early error return.

The decorator creates a new `Try[E]` for every function call and passes it as the first argument.

Callers do not pass this argument themselves.

```python
@propagates
def parse_and_double(q: Try[str], value: str) -> Result[int, str]:
    number = q(parse_number(value))

    return Ok(number * 2)


result = parse_and_double("21")  # Ok(value=42)
```

Here `parse_number()` returns `Result[int, str]`.

Important:

- The error type in `Try[E]` must match the return type `Result[T, E]`.
- To use a `Result` with a different error type, convert it first: `q(result.map_err(str))`.
- Calling `.propagate()` on an `Err` inside a `@propagates` function raises `MixedPropagateError`.
- Don't catch `Exception` around `q(...)`; that also catches the early exit.
- Other exceptions continue propagating normally.

## `Try[E]`

The type of the first parameter of a `@propagates` function.

You only write it in type hints; the decorator creates an instance automatically.

### `q(result: Result[T, E]) -> T`

Calling the `Try` instance:

- `Ok`: Returns the contained value.
- `Err`: Stops the decorated function, which returns that error as an `Err`.

The error type of the supplied `Result` must match the error type of the `Try` instance.

## `handles_propagate` (deprecated)

```python
def handles_propagate[**P, T, E](
    func: Callable[P, Result[T, E]],
) -> Callable[P, Result[T, E]]:
    ...
```

Converts errors raised by `.propagate()` back into `Err`.

This decorator is deprecated. Use `@propagates` instead.

Unlike `@propagates`, error types used with `.propagate()` are not checked.

## `catches`

```python
def catches[**P, T, E: Exception](
    *exceptions: type[E],
) -> Callable[[Callable[P, T]], Callable[P, Result[T, E]]]:
    ...
```

A decorator factory that converts specified exceptions into `Err` values.

The decorated function's successful return value is automatically wrapped in `Ok`.

If one of the specified exception types is raised, it is returned inside an `Err`.

Example:

```python
@catches(ValueError, TypeError)
def parse_integer(value: str) -> int:
    return int(value)
```

Behavior:

- Normal return: `Ok(value)`
- Specified exception: `Err(exception)`
- Other exceptions: Propagate normally.

Exception matching uses `isinstance()`, so subclasses of the specified exception types are also caught.

The decorator preserves the original function's parameter information through its generic typing.

Important:

`catches` is designed for synchronous functions. It is not async-aware.

Use this when adapting an existing exception-based operation into the `Result` pattern.

---

# Helpers

## `from_optional`

```python
def from_optional[T, E](
    value: T | None,
    err: E,
) -> Result[T, E]:
    ...
```

Converts an optional value into a `Result`.

Behavior:

- If `value` is not `None`, returns `Ok(value)`.
- If `value` is `None`, returns `Err(err)`.

Example:

```python
user = users.get(user_id)

result = from_optional(
    user,
    LookupError("User not found"),
)
```

The function checks specifically for `None`, not truthiness.

Therefore, values such as `0`, `False`, and empty strings are valid successful values.

Use this when converting APIs that return `T | None` into the explicit `Result` model.

---

# Choosing the Right Operation

| Situation | Use |
|---|---|
| Represent success or failure | `Ok` / `Err` |
| Declare a function that can fail | `Result[T, E]` |
| Check which variant is present | `is_ok()` / `is_err()` |
| Extract a successful value with fail-fast behavior | `unwrap()` |
| Extract a successful value with a custom failure message | `expect()` |
| Provide a fallback value | `unwrap_or()` |
| Compute a fallback from the error | `unwrap_or_else()` |
| Transform a successful value | `map()` |
| Transform an error | `map_err()` |
| Chain another fallible operation | `and_then()` |
| Return an error early | `q(result)` |
| Enable early error return | `@propagates` |
| Convert selected exceptions into `Err` | `@catches` |
| Convert `T | None` into `Result[T, E]` | `from_optional()` |

---

# Pattern Matching

`Ok` and `Err` support Python structural pattern matching.

Example:

```python
match result:
    case Ok(value):
        print(f"Success: {value}")

    case Err(error):
        print(f"Failure: {error}")
```

They can also be inspected using `isinstance()`:

```python
if isinstance(result, Ok):
    value = result.value

elif isinstance(result, Err):
    error = result.error
```

Prefer these approaches when direct access to the variant's attributes and static type narrowing are needed.
