from typing import cast

import pytest

from pyconstructs.pyresult import Err, Ok, PropagateError, Result, UnwrapError, catches

# Give Pyright the missing generic type information.
_PROPAGATE_ERROR_STR = cast(
    type[PropagateError[str]],
    PropagateError,
)


def test_is_ok() -> None:
    assert Ok(123).is_ok()
    assert not Err("error").is_ok()


def test_is_err() -> None:
    assert Err("error").is_err()
    assert not Ok(123).is_err()


def test_unwrap() -> None:
    assert Ok(123).unwrap() == 123

    with pytest.raises(UnwrapError):
        Err("error").unwrap()


def test_expect() -> None:
    assert Ok(123).expect("Failed") == 123

    with pytest.raises(UnwrapError, match="Custom message"):
        Err("error").expect("Custom message")


def test_unwrap_or() -> None:
    assert Ok(123).unwrap_or(0) == 123
    assert Err("error").unwrap_or(0) == 0


def test_unwrap_or_else() -> None:
    assert Ok(123).unwrap_or_else(lambda error: 0) == 123

    assert Err("error").unwrap_or_else(lambda error: len(error)) == 5


def test_propagate_ok() -> None:
    assert Ok(123).propagate() == 123


def test_propagate_err() -> None:
    original_error = "Something went wrong"

    with pytest.raises(_PROPAGATE_ERROR_STR) as exc:
        Err(original_error).propagate()

    assert exc.value.error == original_error


def propagate_as_result(
    result: Result[int, str],
) -> Result[int, str]:
    try:
        return Ok(result.propagate())

    except _PROPAGATE_ERROR_STR as error:
        return Err(error.error)


def test_propagate_caught_and_converted() -> None:
    assert propagate_as_result(Ok(123)) == Ok(123)
    assert propagate_as_result(Err("failure")) == Err("failure")


def test_pattern_matching() -> None:
    def identify(result: Result[int, str]) -> str:
        match result:
            case Ok(value):
                return f"Success: {value}"
            case Err(error):
                return f"Failure: {error}"

    assert identify(Ok(123)) == "Success: 123"
    assert identify(Err("oops")) == "Failure: oops"


def test_catches() -> None:
    @catches(ValueError)
    def catch(a: str) -> int:
        return int(a)

    assert catch("24342") == Ok(24342)
    assert catch("foot").is_err()
    with pytest.raises(TypeError):
        catch(None) # type: ignore


