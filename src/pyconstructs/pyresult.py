"""A Rust-style Result type for Python.

A Result is the return value of something that can fail. Instead of
raising an exception, the function returns one of two things:

    Ok(value)   - it worked, and here is the value
    Err(error)  - it failed, and here is why

The caller then decides what to do. Check with is_ok()/is_err(), pull
the value out with unwrap() and friends, or bubble the error up with
propagate().

Example:
    >>> def parse_age(text: str) -> Result[int, str]:
    ...     if text.isdigit():
    ...         return Ok(int(text))
    ...     return Err("not a number")
    >>> parse_age("42").unwrap()
    42
    >>> parse_age("abc").unwrap_or(0)
    0
"""

import sys
from dataclasses import dataclass, field
from functools import wraps
from typing import Callable, Never, cast


class UnwrapError(Exception):
    """Raised when unwrap() or expect() is called on an Err.

    It means "you assumed this succeeded, but it didn't".
    """


class PropagateError[E](Exception):
    """Raised by propagate() to carry an Err's error up the call stack.

    This is the "early return" trick: propagate() raises this exception,
    and some code higher up catches it and turns it back into an Err.
    The original error is stored on the .error attribute.
    """

    def __init__(self, err: E) -> None:
        """Store the error that is being propagated.

        Args:
            err: The error value from the Err that triggered this.
        """
        self.error: E = err
        super().__init__(str(err))


@dataclass(frozen=True, match_args=False)
class _Result[T, E]:
    """Shared base class for Ok and Err. Don't create this directly.

    All the methods live here so that both Ok and Err get them. Each
    method checks which kind it is (Ok or Err) and acts accordingly.

    Type parameters:
        T: The type of the success value (what Ok holds).
        E: The type of the error value (what Err holds).
    """

    def propagate(self) -> T:
        """Get the value if Ok, otherwise raise PropagateError.

        Like Rust's `?` operator. Use it to avoid writing "if err:
        return err" after every call. Something higher up must catch
        PropagateError and convert it back into an Err.

        Returns:
            The value inside Ok.

        Raises:
            PropagateError: If this is an Err. Holds the error in .error.
            TypeError: If this is somehow neither Ok nor Err.

        Example:
            >>> Ok(5).propagate()
            5
        """
        if isinstance(self, Ok):
            return self.value
        if isinstance(self, Err):
            raise PropagateError(self.error)
        raise TypeError("Neither Ok or Err")

    def is_ok(self) -> bool:
        """Return True if this is an Ok, False if it's an Err.

        Example:
            >>> Ok(1).is_ok()
            True
            >>> Err("bad").is_ok()
            False
        """
        return isinstance(self, Ok)

    def is_err(self) -> bool:
        """Return True if this is an Err, False if it's an Ok.

        Example:
            >>> Err("bad").is_err()
            True
        """
        return isinstance(self, Err)

    def unwrap(self) -> T:
        """Get the value if Ok, otherwise raise UnwrapError.

        Only use this when you are sure it's an Ok, or when crashing on
        an Err is what you want. If you're not sure, use unwrap_or or
        unwrap_or_else instead.

        Returns:
            The value inside Ok.

        Raises:
            UnwrapError: If this is an Err.

        Example:
            >>> Ok(5).unwrap()
            5
        """
        if isinstance(self, Ok):
            return self.value
        else:
            raise UnwrapError("Unwrapped on an Err")

    def expect(self, message: str) -> T:
        """Like unwrap(), but you choose the error message.

        Handy for explaining *why* you thought it would succeed, which
        makes the crash easier to debug later.

        Args:
            message: Text for the UnwrapError if this is an Err.

        Returns:
            The value inside Ok.

        Raises:
            UnwrapError: If this is an Err, with your message.

        Example:
            >>> Ok(5).expect("config should always load")
            5
        """
        if isinstance(self, Ok):
            return self.value
        else:
            raise UnwrapError(message)

    def unwrap_or[U](self, default: U) -> T | U:
        """Get the value if Ok, otherwise return a fallback.

        The default is always created up front, even if it ends up
        unused. If making it is expensive, use unwrap_or_else.

        Args:
            default: What to return if this is an Err.

        Returns:
            The Ok value, or the default.

        Example:
            >>> Ok(5).unwrap_or(0)
            5
            >>> Err("bad").unwrap_or(0)
            0
        """
        if isinstance(self, Ok):
            return self.value

        return default

    def unwrap_or_else[U](self, func: Callable[[E], U]) -> T | U:
        """Get the value if Ok, otherwise compute a fallback from the error.

        Unlike unwrap_or, the function only runs when it's an Err, and it
        receives the error so it can build the fallback from it.

        Args:
            func: Called with the error if this is an Err. Whatever it
                returns becomes the result.

        Returns:
            The Ok value, or whatever func returns.

        Raises:
            TypeError: If this is somehow neither Ok nor Err.

        Example:
            >>> Err("bad").unwrap_or_else(len)
            3
        """
        if isinstance(self, Ok):
            return self.value

        if isinstance(self, Err):
            return func(self.error)
        raise TypeError("Neither Ok nor Err")

    def map[O](self, func: Callable[[T], O]) -> Result[O, E]:
        """Transform the Ok value while leaving error results unchanged"""


        if isinstance(self, Err):
            return self
        if isinstance(self, Ok):
            return Ok(func(self.value))

        raise TypeError("Neither Ok or Err")

    def map_err[F](self, func: Callable[[E], F]) -> Result[T, F]:
        """Transform the error value while leaving successful results unchanged.

        If this is an Ok, it is returned unchanged. If this is an Err,
        func is applied to its error and a new Err is returned.

        Args:
            func: A function that transforms the error value.

        Returns:
            The original Ok, or a new Err containing the transformed error.

        Raises:
            Any exception raised by func will propagate normally.

        Example:
            >>> Err("something went wrong").map_err(str.upper)
            Err(error='SOMETHING WENT WRONG')
        """
        if isinstance(self, Ok):
            return self
        if isinstance(self, Err):
            return Err(func(self.error))

        raise TypeError("Neither Ok or Err")


    def and_then[O, F](self, func: Callable[[T], Result[O, F]]) -> Result[O, E | F]:
        if isinstance(self, Err):
            return self

        if isinstance(self, Ok):
            return func(self.value)


        raise TypeError("Neither Ok or Err")



@dataclass(frozen=True)
class Ok[T](_Result[T, Never]):
    """The success case. Holds the value that was produced.

        Frozen, so once created it can't be changed.

        Attributes:# pyconstructs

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

            value: The successful result.

        Example:
            >>> Ok(42).value
            42
    """

    value: T


@dataclass(frozen=True, init=False)
class Err[E](_Result[Never, E]):
    """The failure case. Holds the error describing what went wrong.

    The error can be anything: a string, an exception object, an enum.
    Frozen, so once created it can't be changed.

    Attributes:
        error: The thing that went wrong.

    Example:
        >>> Err("file not found").error
        'file not found'
    """

    __match_args__ = ("error", )

    error: E = field(init=False)

    def __init__(self, error: E) -> None:
        object.__setattr__(self, "error", error)


# Use this in type hints: "this returns an Ok of T or an Err of E".
# (Plain comment on purpose: a type alias can't hold a docstring.)
type Result[T, E] = Ok[T] | Err[E]


def handles_propagate[**P, T, E](
    func: Callable[P, Result[T, E]],
) -> Callable[P, Result[T, E]]:
    """Catch propagated errors and convert them back into Err.

    Decorate a function that returns a Result and uses propagate()
    internally. When propagate() encounters an Err, it raises
    PropagateError. This decorator catches that exception and returns
    an Err containing the original error.

    The decorated function retains its original parameter and return
    type information.

    Type parameters:
        P: The decorated function's parameter specification.
        T: The success value type returned by the decorated function.
        E: The error type returned by the decorated function.

    Args:
        func: A function returning Result[T, E].

    Returns:
        A wrapped function with the same signature and return type.

    Raises:
        Any exception other than PropagateError raised by the original
        function will continue propagating normally.

    Important:
        Any PropagateError raised inside the decorated function is
        assumed to contain an error of type E. Python cannot statically
        enforce this assumption.

    Example:
        >>> @handles_propagate
        ... def load_data() -> Result[str, str]:
        ...     content = read_file().propagate()
        ...     return Ok(content)
    """

    @wraps(func)
    def wrapper(
        *args: P.args,
        **kwargs: P.kwargs,
    ) -> Result[T, E]:
        try:
            return func(*args, **kwargs)

        except PropagateError:
            # Exception handlers cannot preserve generic type information.
            # Tell the type checker which error type this function expects.
            typed_error = cast(PropagateError[E], sys.exception())
            return Err(typed_error.error)

    return wrapper


def catches[**P, T, E](
    *exceptions: type[E],
) -> Callable[[Callable[P, T]], Callable[P, Result[T, E]]]:

    def decorator(func: Callable[P, T]) -> Callable[P, Result[T, E]]:

        @wraps(func)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> Result[T, E]:

            try:
                ok = func(*args, **kwargs)
                return Ok(ok)
            except Exception as e:
                if not isinstance(e, exceptions):
                    raise
                return Err(e)

        return wrapper

    return decorator


def from_optional[T, E](value: T | None, err: E) -> Result[T, E]:
    if value is None:
        return Err(err)

    return Ok(value)
