# pyright: strict

from dataclasses import FrozenInstanceError
from inspect import signature
from typing import cast

import pytest

from pyconstructs.pyresult import (
    Err,
    Ok,
    PropagateError,
    Result,
    UnwrapError,
    catches,
    from_optional,
    handles_propagate,
)


# Give Pyright the missing generic type information.
_PROPAGATE_ERROR_STR: type[PropagateError[str]] = cast(
    type[PropagateError[str]],
    PropagateError,
)

_PROPAGATE_ERROR_OBJECT: type[PropagateError[object]] = cast(
    type[PropagateError[object]],
    PropagateError,
)


# ---------------------------------------------------------------------------
# Ok / Err
# ---------------------------------------------------------------------------


def test_is_ok() -> None:
    assert Ok(123).is_ok()
    assert not Err("error").is_ok()


def test_is_err() -> None:
    assert Err("error").is_err()
    assert not Ok(123).is_err()


def test_result_values_are_immutable() -> None:
    ok = Ok(123)
    err = Err("failure")

    with pytest.raises(FrozenInstanceError):
        setattr(ok, "value", 456)

    with pytest.raises(FrozenInstanceError):
        setattr(err, "error", "different error")


# ---------------------------------------------------------------------------
# unwrap / expect
# ---------------------------------------------------------------------------


def test_unwrap() -> None:
    assert Ok(123).unwrap() == 123

    with pytest.raises(UnwrapError, match="Unwrapped on an Err"):
        Err("error").unwrap()


def test_expect() -> None:
    assert Ok(123).expect("Failed") == 123

    with pytest.raises(UnwrapError, match="Custom message"):
        Err("error").expect("Custom message")


def test_expect_preserves_empty_message() -> None:
    with pytest.raises(UnwrapError) as exc:
        Err("error").expect("")

    assert exc.value.args == ("",)


# ---------------------------------------------------------------------------
# unwrap_or / unwrap_or_else
# ---------------------------------------------------------------------------


def test_unwrap_or() -> None:
    assert Ok(123).unwrap_or(0) == 123
    assert Err("error").unwrap_or(0) == 0

    assert Ok(0).unwrap_or(123) == 0
    assert Ok("").unwrap_or("fallback") == ""


def test_unwrap_or_returns_original_default() -> None:
    fallback = object()

    result = Err("error").unwrap_or(fallback)

    assert result is fallback


def test_unwrap_or_else() -> None:
    def fallback(error: str) -> int:
        return len(error)

    def unused_fallback(error: object) -> int:
        return 0

    assert Ok(123).unwrap_or_else(unused_fallback) == 123
    assert Err("error").unwrap_or_else(fallback) == 5


def test_unwrap_or_else_does_not_call_fallback_for_ok() -> None:
    calls: list[object] = []

    def fallback(error: object) -> int:
        calls.append(error)
        return 0

    assert Ok(123).unwrap_or_else(fallback) == 123
    assert calls == []


def test_unwrap_or_else_receives_original_error() -> None:
    original_error = object()
    received_errors: list[object] = []

    def fallback(error: object) -> str:
        received_errors.append(error)
        return "fallback"

    result = Err(original_error).unwrap_or_else(fallback)

    assert result == "fallback"
    assert received_errors == [original_error]
    assert received_errors[0] is original_error


def test_unwrap_or_else_handles_falsey_error() -> None:
    calls: list[str] = []

    def fallback(error: str) -> str:
        calls.append(error)
        return "fallback"

    result = Err("").unwrap_or_else(fallback)

    assert result == "fallback"
    assert calls == [""]


# ---------------------------------------------------------------------------
# propagate
# ---------------------------------------------------------------------------


def test_propagate_ok() -> None:
    assert Ok(123).propagate() == 123


def test_propagate_err() -> None:
    original_error = "Something went wrong"

    with pytest.raises(_PROPAGATE_ERROR_STR) as exc:
        Err(original_error).propagate()

    assert exc.value.error == original_error
    assert str(exc.value) == original_error


def test_propagate_preserves_error_identity() -> None:
    original_error = object()

    with pytest.raises(_PROPAGATE_ERROR_OBJECT) as exc:
        Err(original_error).propagate()

    assert exc.value.error is original_error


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


# ---------------------------------------------------------------------------
# handles_propagate
# ---------------------------------------------------------------------------


def test_handles_propagate_success() -> None:
    @handles_propagate
    def get_value(result: Result[int, str]) -> Result[int, str]:
        return Ok(result.propagate() + 1)

    assert get_value(Ok(123)) == Ok(124)


def test_handles_propagate_converts_error() -> None:
    @handles_propagate
    def get_value(result: Result[int, str]) -> Result[int, str]:
        return Ok(result.propagate() + 1)

    assert get_value(Err("failure")) == Err("failure")


def test_handles_propagate_short_circuits() -> None:
    calls: list[str] = []

    @handles_propagate
    def process(result: Result[int, str]) -> Result[int, str]:
        value = result.propagate()
        calls.append("continued")
        return Ok(value)

    assert process(Err("failure")) == Err("failure")
    assert calls == []

    assert process(Ok(123)) == Ok(123)
    assert calls == ["continued"]


def test_handles_propagate_does_not_catch_other_exceptions() -> None:
    @handles_propagate
    def fail() -> Result[int, str]:
        raise ValueError("unexpected failure")

    with pytest.raises(ValueError, match="unexpected failure"):
        fail()


def test_handles_propagate_preserves_function_metadata() -> None:
    def original(value: int, *, enabled: bool = False) -> Result[int, str]:
        return Ok(value)

    decorated = handles_propagate(original)

    assert signature(decorated) == signature(original)
    assert cast(str, getattr(decorated, "__name__")) == "original"
    assert cast(object, getattr(decorated, "__wrapped__")) is original


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------


def test_map_transforms_ok() -> None:
    result = Ok(123).map(str)

    assert result == Ok("123")


def test_map_passes_original_value_to_callback() -> None:
    original_value = object()
    received_values: list[object] = []

    def transform(value: object) -> str:
        received_values.append(value)
        return "transformed"

    result = Ok(original_value).map(transform)

    assert result == Ok("transformed")
    assert len(received_values) == 1
    assert received_values[0] is original_value


def test_map_preserves_err_identity() -> None:
    original: Result[int, str] = Err("failure")

    result = original.map(str)

    assert result is original


def test_map_does_not_call_function_for_err() -> None:
    calls: list[int] = []

    def transform(value: int) -> str:
        calls.append(value)
        return str(value)

    original: Result[int, str] = Err("failure")
    original.map(transform)

    assert calls == []


def test_map_allows_nested_results() -> None:
    inner: Result[str, str] = Err("inner failure")

    result = Ok(123).map(lambda value: inner)

    assert isinstance(result, Ok)
    assert result.value is inner


def test_map_propagates_callback_exceptions() -> None:
    def transform(value: int) -> str:
        raise ValueError("transformation failed")

    with pytest.raises(ValueError, match="transformation failed"):
        Ok(123).map(transform)


# ---------------------------------------------------------------------------
# map_err
# ---------------------------------------------------------------------------


def test_map_err_transforms_error() -> None:
    def transform(error: int) -> str:
        return f"HTTP {error}"

    result = Err(404).map_err(transform)

    assert result == Err("HTTP 404")


def test_map_err_leaves_ok_unchanged() -> None:
    original = Ok(123)

    def transform(error: object) -> str:
        return str(error)

    result = original.map_err(transform)

    assert result is original
    assert result == Ok(123)


def test_map_err_preserves_original_error() -> None:
    original_error = object()

    def transform(error: object) -> str:
        return str(error)

    result = Err(original_error).map_err(transform)

    assert isinstance(result, Err)
    assert result.error == str(original_error)
    assert result.error is not original_error


def test_map_err_does_not_call_function_for_ok() -> None:
    calls: list[object] = []

    def transform(error: object) -> str:
        calls.append(error)
        return "transformed"

    Ok(123).map_err(transform)

    assert calls == []


def test_map_err_propagates_exceptions() -> None:
    def transform(error: str) -> str:
        raise ValueError("transformation failed")

    with pytest.raises(ValueError, match="transformation failed"):
        Err("failure").map_err(transform)


# ---------------------------------------------------------------------------
# and_then
# ---------------------------------------------------------------------------


def test_and_then_returns_ok_from_callback() -> None:
    original: Result[int, str] = Ok(123)

    result = original.and_then(lambda value: Ok(str(value)))

    assert result == Ok("123")


def test_and_then_returns_err_from_callback() -> None:
    original: Result[int, str] = Ok(123)

    def reject(value: int) -> Result[str, str]:
        return Err(f"Rejected value: {value}")

    result = original.and_then(reject)

    assert result == Err("Rejected value: 123")


def test_and_then_returns_callback_result_unchanged() -> None:
    original: Result[int, str] = Ok(123)
    expected: Result[str, str] = Ok("transformed")

    result = original.and_then(lambda value: expected)

    assert result is expected


def test_and_then_returns_callback_err_unchanged() -> None:
    original: Result[int, str] = Ok(123)
    expected: Result[str, str] = Err("callback failure")

    result = original.and_then(lambda value: expected)

    assert result is expected


def test_and_then_preserves_original_err_identity() -> None:
    original: Result[int, str] = Err("original failure")

    result = original.and_then(lambda value: Ok(str(value)))

    assert result is original


def test_and_then_does_not_call_function_for_err() -> None:
    calls: list[int] = []

    def transform(value: int) -> Result[str, str]:
        calls.append(value)
        return Ok(str(value))

    original: Result[int, str] = Err("failure")
    original.and_then(transform)

    assert calls == []


def test_and_then_passes_original_value_to_callback() -> None:
    received_values: list[int] = []

    def transform(value: int) -> Result[str, str]:
        received_values.append(value)
        return Ok(str(value))

    original: Result[int, str] = Ok(123)
    result = original.and_then(transform)

    assert result == Ok("123")
    assert received_values == [123]


def test_and_then_propagates_callback_exceptions() -> None:
    def transform(value: int) -> Result[str, str]:
        raise ValueError("operation failed")

    original: Result[int, str] = Ok(123)

    with pytest.raises(ValueError, match="operation failed"):
        original.and_then(transform)


# ---------------------------------------------------------------------------
# catches
# ---------------------------------------------------------------------------


def test_catches_success() -> None:
    @catches(ValueError)
    def parse(text: str) -> int:
        return int(text)

    assert parse("24342") == Ok(24342)


def test_catches_selected_exception() -> None:
    @catches(ValueError)
    def parse(text: str) -> int:
        return int(text)

    result = parse("not a number")

    assert isinstance(result, Err)
    assert isinstance(result.error, ValueError)


def test_catches_preserves_exception_instance() -> None:
    original_error = ValueError("failure")

    @catches(ValueError)
    def fail() -> int:
        raise original_error

    result = fail()

    assert isinstance(result, Err)
    assert result.error is original_error


def test_catches_multiple_exception_types() -> None:
    @catches(ValueError, TypeError)
    def parse(value: str | None) -> int:
        if value is None:
            raise TypeError("value cannot be None")

        return int(value)

    assert isinstance(parse("123"), Ok)
    assert isinstance(parse("invalid"), Err)
    assert isinstance(parse(None), Err)


def test_catches_does_not_catch_unselected_exception() -> None:
    @catches(ValueError)
    def parse(value: str | None) -> int:
        if value is None:
            raise TypeError("value cannot be None")

        return int(value)

    with pytest.raises(TypeError):
        parse(None)


def test_catches_exception_subclasses() -> None:
    @catches(ValueError)
    def fail() -> int:
        raise UnicodeDecodeError(
            "utf-8",
            b"\xff",
            0,
            1,
            "invalid start byte",
        )

    result = fail()

    assert isinstance(result, Err)
    assert isinstance(result.error, UnicodeDecodeError)


def test_catches_supports_arguments_and_keyword_arguments() -> None:
    @catches(ValueError)
    def calculate(value: str, multiplier: int = 1) -> int:
        return int(value) * multiplier

    assert calculate("10", multiplier=5) == Ok(50)


def test_catches_does_not_catch_base_exceptions() -> None:
    @catches(Exception)
    def interrupt() -> int:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        interrupt()


# ---------------------------------------------------------------------------
# from_optional
# ---------------------------------------------------------------------------


def test_from_optional_with_value() -> None:
    assert from_optional(123, "missing") == Ok(123)


def test_from_optional_with_none() -> None:
    assert from_optional(None, "missing") == Err("missing")


def test_from_optional_preserves_original_error() -> None:
    original_error = object()
    value: str | None = None

    result = from_optional(value, original_error)

    assert isinstance(result, Err)
    assert result.error is original_error


@pytest.mark.parametrize(
    "value",
    [
        0,
        False,
        "",
        [],
        {},
        (),
    ],
)
def test_from_optional_accepts_falsey_values(value: object) -> None:
    result = from_optional(value, "missing")

    assert isinstance(result, Ok)
    assert result.value is value


# ---------------------------------------------------------------------------
# Pattern matching
# ---------------------------------------------------------------------------


def test_pattern_matching() -> None:
    def identify(result: Result[int, str]) -> str:
        match result:
            case Ok(value):
                return f"Success: {value}"
            case Err(error):
                return f"Failure: {error}"

    assert identify(Ok(123)) == "Success: 123"
    assert identify(Err("oops")) == "Failure: oops"
