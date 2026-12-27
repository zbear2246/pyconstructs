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
    """The success case. Holds the value that was produced"""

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


def catches[**P, T, E: Exception](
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


__all__ = ["Result", "Ok", "Err", "handles_propagate", "catches", "from_optional"]
