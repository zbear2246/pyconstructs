"""A Rust-style Result type for Python.

A Result is the return value of something that can fail. Instead of
raising an exception, the function returns one of two things:

    Ok(value)   - it worked, and here is the value
    Err(error)  - it failed, and here is why

The caller then decides what to do. Check with is_ok()/is_err(), pull
the value out with unwrap() and friends, or use @propagates to pass the
error up to the caller.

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

from collections.abc import Callable
from typing import Concatenate, Never, deprecated

class UnwrapError(Exception):
    """Raised when unwrap() or expect() is called on an Err.

    It means "you assumed this succeeded, but it didn't".
    """

class PropagateError[E](Exception):
    """Raised to carry an Err's error up to the decorator.

    This is the "early return" trick: calling a Try (or the deprecated
    propagate()) raises this exception, and the decorator catches it and
    turns it back into an Err. The original error is stored on the
    .error attribute.
    """

    error: E

    def __init__(self, err: E) -> None:
        """Store the error that is being propagated.

        Args:
            err: The error value from the Err that triggered this.
        """
        ...

class MixedPropagateError(Exception):
    """Raised when .propagate() is used inside a @propagates function."""

    def __init__(self) -> None:
        """Set the message explaining how to fix the mistake."""
        ...

class _Result[T, E]:
    """Shared base class for Ok and Err. Don't create this directly.

    All the methods live here so that both Ok and Err get them. Each
    method checks which kind it is (Ok or Err) and acts accordingly.

    Type parameters:
        T: The type of the success value (what Ok holds).
        E: The type of the error value (what Err holds).
    """

    @deprecated("please use the new Try")
    def propagate(self) -> T:
        """Get the value if Ok, otherwise raise PropagateError.

        Deprecated: use @propagates and call q(result) instead, which
        also lets the type checker check the error type.

        Returns:
            The value inside Ok.

        Raises:
            PropagateError: If this is an Err. Holds the error in .error.
            TypeError: If this is somehow neither Ok nor Err.

        Example:
            >>> Ok(5).propagate()
            5
        """
        ...

    def is_ok(self) -> bool:
        """Return True if this is an Ok, False if it's an Err.

        This does not narrow the type. Use match or isinstance when you
        need what's inside.

        Example:
            >>> Ok(1).is_ok()
            True
            >>> Err("bad").is_ok()
            False
        """
        ...

    def is_err(self) -> bool:
        """Return True if this is an Err, False if it's an Ok.

        This does not narrow the type. Use match or isinstance when you
        need what's inside.

        Example:
            >>> Err("bad").is_err()
            True
        """
        ...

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
        ...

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
        ...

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
        ...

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
        ...

    def map[O](self, func: Callable[[T], O]) -> Result[O, E]:
        """Transform the Ok value while leaving error results unchanged.

        Args:
            func: A function that transforms the success value.

        Returns:
            A new Ok containing the transformed value, or the original Err.

        Example:
            >>> Ok(5).map(str)
            Ok(value='5')
        """
        ...

    def map_err[F](self, func: Callable[[E], F]) -> Result[T, F]:
        """Transform the error value while leaving successful results unchanged.

        If this is an Ok, it is returned unchanged. If it's an Err,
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
        ...

    def and_then[O, F](
        self,
        func: Callable[[T], Result[O, F]],
    ) -> Result[O, E | F]:
        """Run another fallible step on the Ok value.

        Args:
            func: Called with the Ok value. Must return a Result.

        Returns:
            Whatever func returns, or the original Err.

        Example:
            >>> Ok(5).and_then(lambda n: Ok(n + 1))
            Ok(value=6)
        """
        ...

class Ok[T](_Result[T, Never]):
    """The success case. Holds the value that was produced."""

    value: T

    def __init__(self, value: T) -> None: ...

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

    __match_args__ = ("error",)
    error: E

    def __init__(self, error: E) -> None:
        """Store the error.

        Args:
            error: The thing that went wrong.
        """
        ...

type Result[T, E] = Ok[T] | Err[E]
"""An Ok holding a T, or an Err holding an E."""

@deprecated("This method has been deprecated, please use the new propagates decorator")
def handles_propagate[**P, T, E](
    func: Callable[P, Result[T, E]],
) -> Callable[P, Result[T, E]]:
    """Catch propagated errors and convert them back into Err.

    Deprecated: use @propagates instead.

    Args:
        func: A function returning Result[T, E] that uses propagate().

    Returns:
        A wrapped function with the same signature and return type.

    Raises:
        Any exception other than PropagateError raised by the original
        function will continue propagating normally.

    Important:
        Any PropagateError raised inside the decorated function is
        assumed to contain an error of type E. This is not checked.

    Example:
        >>> @handles_propagate
        ... def load_data() -> Result[str, str]:
        ...     content = read_file().propagate()
        ...     return Ok(content)
    """
    ...

class Try[E]:
    """Unwraps Results inside a @propagates function.

    The decorator creates one and passes it in as the first argument.
    You only write Try[E] in the type hint, where E is your error type.
    """

    errors: list[E]

    def __init__(self) -> None:
        """Start with an empty list of propagated errors."""
        ...

    def __call__[T](self, result: Result[T, E]) -> T:
        """Return the Ok value, or stop the function on an Err.

        Args:
            result: A Result whose error type matches this Try.

        Returns:
            The value inside Ok.

        Raises:
            PropagateError: If result is an Err. @propagates catches it.
        """
        ...

def propagates[**P, T, E](
    func: Callable[Concatenate[Try[E], P], Result[T, E]],
) -> Callable[P, Result[T, E]]:
    """Let a function exit early with an Err by calling q(result).

    The function takes a Try[E] as its first parameter. Callers don't
    pass it. Type checkers flag Results with the wrong error type.

    Args:
        func: A function taking a Try[E] first and returning Result[T, E].

    Returns:
        The wrapped function, without the Try parameter.

    Raises:
        MixedPropagateError: If .propagate() raised inside the function.

    Example:
        >>> @propagates
        ... def double(q: Try[str], r: Result[int, str]) -> Result[int, str]:
        ...     return Ok(q(r) * 2)
        >>> double(Ok(5))
        Ok(value=10)
    """
    ...

def catches[**P, T, E: Exception](
    *exceptions: type[E],
) -> Callable[[Callable[P, T]], Callable[P, Result[T, E]]]:
    """Turn the listed exceptions into Err and normal returns into Ok.

    Args:
        *exceptions: The exception types to catch. Any other exception
            is raised as usual.

    Returns:
        A decorator that makes a function return a Result.

    Example:
        >>> @catches(ValueError)
        ... def parse(text: str) -> int:
        ...     return int(text)
        >>> parse("5")
        Ok(value=5)
    """
    ...

def from_optional[T, E](value: T | None, err: E) -> Result[T, E]:
    """Turn a value that might be None into a Result.

    Args:
        value: The value to check.
        err: The error to use if value is None.

    Returns:
        Err(err) if value is None, otherwise Ok(value).

    Example:
        >>> from_optional(None, "missing")
        Err(error='missing')
    """
    ...

__all__ = [
    "Err",
    "Ok",
    "Result",
    "Try",
    "catches",
    "from_optional",
    "handles_propagate",
    "propagates",
]
