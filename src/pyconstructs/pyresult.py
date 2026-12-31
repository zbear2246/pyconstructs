import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import wraps
from typing import Concatenate, Never, cast
from warnings import deprecated


class UnwrapError(Exception):
    pass


class PropagateError[E](Exception):
    def __init__(self, err: E) -> None:
        self.error: E = err
        super().__init__(str(err))


class MixedPropagateError(Exception):
    def __init__(self) -> None:
        message: str = (
            ".propagate() was used inside a @propagates function. "
            "Replace result.propagate() with q(result), where q is your Try argument. "
            "If you can't switch yet, use @handles_propagate (deprecated) instead."
        )

        super().__init__(message)


@dataclass(frozen=True, match_args=False)
class _Result[T, E]:
    @deprecated("please use the new Try")
    def propagate(self) -> T:
        if isinstance(self, Ok):
            return self.value
        if isinstance(self, Err):
            raise PropagateError(self.error)
        raise TypeError("Neither Ok or Err")

    def is_ok(self) -> bool:
        return isinstance(self, Ok)

    def is_err(self) -> bool:
        return isinstance(self, Err)

    def unwrap(self) -> T:
        if isinstance(self, Ok):
            return self.value
        else:
            raise UnwrapError("Unwrapped on an Err")

    def expect(self, message: str) -> T:
        if isinstance(self, Ok):
            return self.value
        else:
            raise UnwrapError(message)

    def unwrap_or[U](self, default: U) -> T | U:
        if isinstance(self, Ok):
            return self.value

        return default

    def unwrap_or_else[U](self, func: Callable[[E], U]) -> T | U:
        if isinstance(self, Ok):
            return self.value

        if isinstance(self, Err):
            return func(self.error)
        raise TypeError("Neither Ok or Err")

    def map[O](self, func: Callable[[T], O]) -> Result[O, E]:
        if isinstance(self, Err):
            return self
        if isinstance(self, Ok):
            return Ok(func(self.value))

        raise TypeError("Neither Ok or Err")

    def map_err[F](self, func: Callable[[E], F]) -> Result[T, F]:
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
    value: T


@dataclass(frozen=True, init=False)
class Err[E](_Result[Never, E]):
    __match_args__ = ("error",)

    error: E = field(init=False)

    def __init__(self, error: E) -> None:
        object.__setattr__(self, "error", error)


type Result[T, E] = Ok[T] | Err[E]


@deprecated("This method has been deprecated, please use the new propagates decorator")
def handles_propagate[**P, T, E](
    func: Callable[P, Result[T, E]],
) -> Callable[P, Result[T, E]]:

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


class Try[E]:
    def __init__(self) -> None:
        self.errors: list[E] = []

    def __call__[T](self, result: Result[T, E]) -> T:
        if isinstance(result, Ok):
            return result.value
        else:
            self.errors.append(result.error)
            raise PropagateError(result.error)


def propagates[**P, T, E](
    func: Callable[Concatenate[Try[E], P], Result[T, E]],
) -> Callable[P, Result[T, E]]:

    @wraps(func)
    def wrapper(
        *args: P.args,
        **kwargs: P.kwargs,
    ) -> Result[T, E]:
        q = Try[E]()
        try:
            return func(q, *args, **kwargs)
        except PropagateError:
            if not q.errors:
                raise MixedPropagateError
            return Err(q.errors[-1])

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
