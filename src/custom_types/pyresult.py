from dataclasses import dataclass
from typing import Never, Callable


class UnwrapError(Exception):
    pass

class PropagateError[E](Exception):
    def __init__(self, err: E) -> None:
        self.error = err

@dataclass(frozen=True)
class _Result[T, E]:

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

    def unwrap_or[U](self, default: U) ->  T | U:
        if isinstance(self, Ok):
            return self.value

        return default

    def unwrap_or_else[U](self, func: Callable[[E], U]) -> T | U:
        if isinstance(self, Ok):
            return self.value

        if isinstance(self, Err):
            return func(self.error)
        raise TypeError("Neither Ok nor Err")



@dataclass(frozen=True)
class Ok[T](_Result[T, Never]):
    value: T


@dataclass(frozen=True)
class Err[E](_Result[Never, E]):
    error: E


type Result[T, E] = Ok[T] | Err[E]
