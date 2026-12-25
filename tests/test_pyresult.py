# pyright: strict

from collections.abc import Callable
from dataclasses import FrozenInstanceError
from inspect import signature
from typing import Never, assert_type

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


# ---------------------------------------------------------------------------
# Typing helpers
# ---------------------------------------------------------------------------


def _never_fallback(_error: Never) -> str:
    return "fallback"


def _never_called(_value: Never) -> Result[str, str]:
    raise AssertionError("This callback should never be called")


# ---------------------------------------------------------------------------
# Ok / Err
# ---------------------------------------------------------------------------


def test_ok_stores_original_value() -> None:
    original = object()
    result = Ok(original)

    assert result.value is original


def test_err_stores_original_error() -> None:
    original = object()
    result = Err(original)

    assert result.error is original


def test_is_ok() -> None:
    assert Ok(123).is_ok()
    assert not Err("failure").is_ok()


def test_is_err() -> None:
    assert Err("failure").is_err()
    assert not Ok(123).is_err()


def test_ok_and_err_equality() -> None:
    assert Ok(123) == Ok(123)
    assert Ok(123) != Ok(456)

    assert Err("failure") == Err("failure")
    assert Err("failure") != Err("different")


def test_ok_and_err_are_not_equal_to_each_other() -> None:
    assert Ok(123) != Err(123)
    assert Err(123) != Ok(123)


def test_ok_and_err_repr() -> None:
    assert repr(Ok(123)) == "Ok(value=123)"
    assert repr(Err("failure")) == "Err(error='failure')"


def test_ok_is_immutable() -> None:
    result = Ok(123)

    with pytest.raises(FrozenInstanceError):
        setattr(result, "value", 456)


def test_err_is_immutable() -> None:
    result = Err("failure")

    with pytest.raises(FrozenInstanceError):
        setattr(result, "error", "different")


def test_immutability_is_shallow() -> None:
    values: list[int] = [1, 2, 3]
    result = Ok(values)

    result.value.append(4)

    assert result.value == [1, 2, 3, 4]


def test_ok_accepts_none() -> None:
    result = Ok(None)

    assert result.is_ok()
    assert result.value is None


def test_err_accepts_none() -> None:
    result = Err(None)

    assert result.is_err()
    assert result.error is None


# ---------------------------------------------------------------------------
# unwrap
# ---------------------------------------------------------------------------


def test_unwrap_returns_value() -> None:
    assert Ok(123).unwrap() == 123


def test_unwrap_returns_original_object() -> None:
    original = object()
    result = Ok(original).unwrap()

    assert result is original


def test_unwrap_raises_on_err() -> None:
    with pytest.raises(UnwrapError, match="Unwrapped on an Err"):
        Err("failure").unwrap()


# ---------------------------------------------------------------------------
# expect
# ---------------------------------------------------------------------------


def test_expect_returns_value() -> None:
    assert Ok(123).expect("Expected success") == 123


def test_expect_raises_with_custom_message() -> None:
    with pytest.raises(UnwrapError, match="Custom message"):
        Err("failure").expect("Custom message")


def test_expect_preserves_empty_message() -> None:
    with pytest.raises(UnwrapError) as exc:
        Err("failure").expect("")

    assert exc.value.args == ("",)


def test_expect_preserves_special_characters() -> None:
    message = "Failure:\n\tInvalid value: 'test'"

    with pytest.raises(UnwrapError) as exc:
        Err("failure").expect(message)

    assert str(exc.value) == message


# ---------------------------------------------------------------------------
# unwrap_or
# ---------------------------------------------------------------------------


def test_unwrap_or_returns_ok_value() -> None:
    assert Ok(123).unwrap_or(0) == 123


def test_unwrap_or_returns_default_for_err() -> None:
    assert Err("failure").unwrap_or(0) == 0


def test_unwrap_or_does_not_replace_falsey_ok_values() -> None:
    assert Ok(0).unwrap_or(123) == 0
    assert Ok(False).unwrap_or(True) is False
    assert Ok("").unwrap_or("fallback") == ""
    assert Ok(()).unwrap_or((1, 2)) == ()


def test_unwrap_or_accepts_different_fallback_type() -> None:
    assert Ok(123).unwrap_or("fallback") == 123
    assert Err("failure").unwrap_or("fallback") == "fallback"


def test_unwrap_or_returns_original_default_object() -> None:
    fallback = object()

    result = Err("failure").unwrap_or(fallback)

    assert result is fallback


def test_unwrap_or_returns_original_ok_object() -> None:
    original = object()

    result = Ok(original).unwrap_or("fallback")

    assert result is original


# ---------------------------------------------------------------------------
# unwrap_or_else
# ---------------------------------------------------------------------------


def test_unwrap_or_else_returns_ok_value() -> None:
    def fallback(error: str) -> int:
        return len(error)

    assert Ok(123).unwrap_or_else(fallback) == 123


def test_unwrap_or_else_computes_fallback() -> None:
    def fallback(error: str) -> int:
        return len(error)

    assert Err("failure").unwrap_or_else(fallback) == 7


def test_unwrap_or_else_only_calls_fallback_for_err() -> None:
    calls: list[str] = []

    def fallback(error: str) -> int:
        calls.append(error)
        return 0

    result = Ok(123).unwrap_or_else(fallback)

    assert result == 123
    assert calls == []


def test_unwrap_or_else_calls_fallback_once() -> None:
    calls: list[str] = []

    def fallback(error: str) -> int:
        calls.append(error)
        return len(error)

    result = Err("failure").unwrap_or_else(fallback)

    assert result == 7
    assert calls == ["failure"]


def test_unwrap_or_else_receives_original_error() -> None:
    original = object()
    received: list[object] = []

    def fallback(error: object) -> str:
        received.append(error)
        return "fallback"

    result = Err(original).unwrap_or_else(fallback)

    assert result == "fallback"
    assert len(received) == 1
    assert received[0] is original


def test_unwrap_or_else_handles_falsey_errors() -> None:
    calls: list[str] = []

    def fallback(error: str) -> str:
        calls.append(error)
        return "fallback"

    result = Err("").unwrap_or_else(fallback)

    assert result == "fallback"
    assert calls == [""]


def test_unwrap_or_else_propagates_callback_exceptions() -> None:
    def fallback(error: str) -> int:
        raise ValueError("fallback failed")

    with pytest.raises(ValueError, match="fallback failed"):
        Err("failure").unwrap_or_else(fallback)


# ---------------------------------------------------------------------------
# propagate
# ---------------------------------------------------------------------------


def test_propagate_returns_ok_value() -> None:
    assert Ok(123).propagate() == 123


def test_propagate_returns_original_object() -> None:
    original = object()

    result = Ok(original).propagate()

    assert result is original


def test_propagate_raises_on_err() -> None:
    original = "Something went wrong"
    expected_exception = PropagateError(original)

    with pytest.raises(type(expected_exception)) as exc:
        Err(original).propagate()

    assert exc.value.error == original
    assert str(exc.value) == original


def test_propagate_preserves_error_identity() -> None:
    original = object()
    expected_exception = PropagateError(original)

    with pytest.raises(type(expected_exception)) as exc:
        Err(original).propagate()

    assert exc.value.error is original


def test_propagate_preserves_falsey_error() -> None:
    original = ""
    expected_exception = PropagateError(original)

    with pytest.raises(type(expected_exception)) as exc:
        Err(original).propagate()

    assert exc.value.error == original


# ---------------------------------------------------------------------------
# handles_propagate
# ---------------------------------------------------------------------------


def test_handles_propagate_success() -> None:
    @handles_propagate
    def process(result: Result[int, str]) -> Result[int, str]:
        return Ok(result.propagate() + 1)

    assert process(Ok(123)) == Ok(124)


def test_handles_propagate_converts_error() -> None:
    @handles_propagate
    def process(result: Result[int, str]) -> Result[int, str]:
        return Ok(result.propagate() + 1)

    assert process(Err("failure")) == Err("failure")


def test_handles_propagate_preserves_error_identity() -> None:
    original = object()

    @handles_propagate
    def process(result: Result[int, object]) -> Result[int, object]:
        return Ok(result.propagate())

    result = process(Err(original))

    assert isinstance(result, Err)
    assert result.error is original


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


def test_handles_propagate_multiple_operations() -> None:
    @handles_propagate
    def add(
        first: Result[int, str],
        second: Result[int, str],
    ) -> Result[int, str]:
        first_value = first.propagate()
        second_value = second.propagate()

        return Ok(first_value + second_value)

    assert add(Ok(10), Ok(20)) == Ok(30)
    assert add(Err("first"), Ok(20)) == Err("first")
    assert add(Ok(10), Err("second")) == Err("second")


def test_handles_propagate_stops_at_first_error() -> None:
    calls: list[str] = []

    @handles_propagate
    def process(
        first: Result[int, str],
        second: Result[int, str],
    ) -> Result[int, str]:
        first_value = first.propagate()
        calls.append("first")

        second_value = second.propagate()
        calls.append("second")

        return Ok(first_value + second_value)

    assert process(Err("first"), Ok(20)) == Err("first")
    assert calls == []

    assert process(Ok(10), Err("second")) == Err("second")
    assert calls == ["first"]


def test_handles_propagate_preserves_returned_err() -> None:
    original: Result[int, str] = Err("failure")

    @handles_propagate
    def process() -> Result[int, str]:
        return original

    result = process()

    assert result is original


def test_handles_propagate_does_not_catch_value_error() -> None:
    @handles_propagate
    def fail() -> Result[int, str]:
        raise ValueError("unexpected failure")

    with pytest.raises(ValueError, match="unexpected failure"):
        fail()


def test_handles_propagate_does_not_catch_keyboard_interrupt() -> None:
    @handles_propagate
    def interrupt() -> Result[int, str]:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        interrupt()


def test_handles_propagate_preserves_function_signature() -> None:
    def original(
        value: Result[int, str],
        *,
        offset: int = 0,
    ) -> Result[int, str]:
        return Ok(value.propagate() + offset)

    decorated = handles_propagate(original)

    assert signature(decorated) == signature(original)

    assert decorated(Ok(10)) == Ok(10)
    assert decorated(Ok(10), offset=5) == Ok(15)


def test_handles_propagate_supports_nested_decorators() -> None:
    @handles_propagate
    def inner(result: Result[int, str]) -> Result[int, str]:
        return Ok(result.propagate() * 2)

    @handles_propagate
    def outer(result: Result[int, str]) -> Result[int, str]:
        return Ok(inner(result).propagate() + 1)

    assert outer(Ok(10)) == Ok(21)
    assert outer(Err("failure")) == Err("failure")


def test_handles_propagate_converts_propagate_error_from_callback() -> None:
    @handles_propagate
    def process(result: Result[int, str]) -> Result[str, str]:
        value = result.propagate()

        def transform(_value: int) -> str:
            raise PropagateError("callback failure")

        return Ok(value).map(transform)

    result = process(Ok(123))

    assert result == Err("callback failure")


def test_handles_propagate_documents_unchecked_error_type() -> None:
    # PropagateError is not statically tied to the decorated function's
    # error type. This test documents that runtime limitation.
    @handles_propagate
    def fail() -> Result[int, str]:
        raise PropagateError(404)

    result = fail()

    assert isinstance(result, Err)
    assert type(result.error) is int


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------


def test_map_transforms_ok() -> None:
    result = Ok(123).map(str)

    assert result == Ok("123")


def test_map_passes_original_value_to_callback() -> None:
    original = object()
    received: list[object] = []

    def transform(value: object) -> str:
        received.append(value)
        return "transformed"

    result = Ok(original).map(transform)

    assert result == Ok("transformed")
    assert len(received) == 1
    assert received[0] is original


def test_map_calls_callback_once() -> None:
    calls: list[int] = []

    def transform(value: int) -> str:
        calls.append(value)
        return str(value)

    result = Ok(123).map(transform)

    assert result == Ok("123")
    assert calls == [123]


def test_map_preserves_err_identity() -> None:
    original: Err[str] = Err("failure")

    result = original.map(str)

    assert result is original


def test_map_does_not_call_callback_for_err() -> None:
    calls: list[int] = []

    def transform(value: int) -> str:
        calls.append(value)
        return str(value)

    original: Err[str] = Err("failure")

    original.map(transform)

    assert calls == []


def test_map_does_not_flatten_nested_results() -> None:
    inner: Result[str, str] = Err("inner failure")

    result = Ok(123).map(lambda _value: inner)

    assert isinstance(result, Ok)
    assert result.value is inner


def test_map_can_return_none() -> None:
    def transform(value: int) -> None:
        return None

    result = Ok(123).map(transform)

    assert isinstance(result, Ok)
    assert result.value is None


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


def test_map_err_passes_original_error_to_callback() -> None:
    original = object()
    received: list[object] = []

    def transform(error: object) -> str:
        received.append(error)
        return "transformed"

    result = Err(original).map_err(transform)

    assert result == Err("transformed")
    assert len(received) == 1
    assert received[0] is original


def test_map_err_creates_new_err() -> None:
    original: Err[int] = Err(404)

    result = original.map_err(str)

    assert isinstance(result, Err)
    assert result is not original
    assert result.error == "404"


def test_map_err_preserves_ok_identity() -> None:
    original: Ok[int] = Ok(123)

    result = original.map_err(str)

    assert result is original


def test_map_err_does_not_call_callback_for_ok() -> None:
    calls: list[object] = []

    def transform(error: object) -> str:
        calls.append(error)
        return "transformed"

    Ok(123).map_err(transform)

    assert calls == []


def test_map_err_handles_falsey_errors() -> None:
    received: list[int] = []

    def transform(error: int) -> str:
        received.append(error)
        return "transformed"

    result = Err(0).map_err(transform)

    assert result == Err("transformed")
    assert received == [0]


def test_map_err_propagates_callback_exceptions() -> None:
    def transform(error: str) -> str:
        raise ValueError("transformation failed")

    with pytest.raises(ValueError, match="transformation failed"):
        Err("failure").map_err(transform)


# ---------------------------------------------------------------------------
# and_then
# ---------------------------------------------------------------------------


def test_and_then_transforms_ok() -> None:
    def transform(value: int) -> Result[str, Never]:
        return Ok(str(value))

    result = Ok(123).and_then(transform)

    assert result == Ok("123")


def test_and_then_passes_original_value_to_callback() -> None:
    received: list[int] = []

    def transform(value: int) -> Result[str, Never]:
        received.append(value)
        return Ok(str(value))

    result = Ok(123).and_then(transform)

    assert result == Ok("123")
    assert received == [123]


def test_and_then_calls_callback_once() -> None:
    calls: list[int] = []

    def transform(value: int) -> Result[str, Never]:
        calls.append(value)
        return Ok(str(value))

    result = Ok(123).and_then(transform)

    assert result == Ok("123")
    assert calls == [123]


def test_and_then_returns_callback_result_unchanged() -> None:
    expected: Result[str, Never] = Ok("transformed")

    def transform(_value: int) -> Result[str, Never]:
        return expected

    result = Ok(123).and_then(transform)

    assert result is expected


def test_and_then_short_circuits_on_err() -> None:
    calls: list[str] = []

    original: Err[str] = Err("failure")

    def transform(_value: Never) -> Result[str, str]:
        calls.append("called")
        return Ok("unexpected")

    result = original.and_then(transform)

    assert result is original
    assert calls == []


def test_and_then_preserves_error_identity() -> None:
    original_error = object()
    original: Err[object] = Err(original_error)

    def transform(_value: Never) -> Result[str, object]:
        raise AssertionError("This callback should never be called")

    result = original.and_then(transform)

    assert result is original
    assert isinstance(result, Err)
    assert result.error is original_error


def test_and_then_propagates_callback_exceptions() -> None:
    def transform(value: int) -> Result[str, Never]:
        raise ValueError("operation failed")

    with pytest.raises(ValueError, match="operation failed"):
        Ok(123).and_then(transform)


# ---------------------------------------------------------------------------
# catches
# ---------------------------------------------------------------------------


def test_catches_success() -> None:
    @catches(ValueError)
    def parse(value: str) -> int:
        return int(value)

    assert parse("123") == Ok(123)


def test_catches_selected_exception() -> None:
    @catches(ValueError)
    def parse(value: str) -> int:
        return int(value)

    result = parse("invalid")

    assert isinstance(result, Err)
    assert isinstance(result.error, ValueError)


def test_catches_preserves_exception_identity() -> None:
    original = ValueError("failure")

    @catches(ValueError)
    def fail() -> int:
        raise original

    result = fail()

    assert isinstance(result, Err)
    assert result.error is original


def test_catches_preserves_exception_message() -> None:
    original = ValueError("invalid input")

    @catches(ValueError)
    def fail() -> int:
        raise original

    result = fail()

    assert isinstance(result, Err)
    assert str(result.error) == "invalid input"


def test_catches_multiple_exception_types() -> None:
    @catches(ValueError, TypeError)
    def parse(value: str | None) -> int:
        if value is None:
            raise TypeError("value cannot be None")

        return int(value)

    assert parse("123") == Ok(123)

    value_error = parse("invalid")
    assert isinstance(value_error, Err)
    assert isinstance(value_error.error, ValueError)

    type_error = parse(None)
    assert isinstance(type_error, Err)
    assert isinstance(type_error.error, TypeError)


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


def test_catches_does_not_catch_unselected_exception() -> None:
    @catches(ValueError)
    def fail() -> int:
        raise TypeError("unexpected")

    with pytest.raises(TypeError, match="unexpected"):
        fail()


def test_catches_does_not_catch_keyboard_interrupt() -> None:
    @catches(Exception)
    def interrupt() -> int:
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        interrupt()


def test_catches_does_not_catch_system_exit() -> None:
    @catches(Exception)
    def exit_program() -> int:
        raise SystemExit(1)

    with pytest.raises(SystemExit):
        exit_program()


def test_catches_supports_positional_arguments() -> None:
    @catches(ValueError)
    def calculate(value: str, multiplier: int) -> int:
        return int(value) * multiplier

    assert calculate("10", 5) == Ok(50)


def test_catches_supports_keyword_arguments() -> None:
    @catches(ValueError)
    def calculate(value: str, multiplier: int = 1) -> int:
        return int(value) * multiplier

    assert calculate("10", multiplier=5) == Ok(50)


def test_catches_preserves_function_signature() -> None:
    def original(
        value: str,
        *,
        multiplier: int = 1,
    ) -> int:
        return int(value) * multiplier

    decorated = catches(ValueError)(original)

    assert signature(decorated) == signature(original)

    assert decorated("10") == Ok(10)
    assert decorated("10", multiplier=5) == Ok(50)


def test_catches_does_not_flatten_nested_results() -> None:
    def produce_result() -> Result[int, str]:
        return Err("inner failure")

    decorated = catches(ValueError)(produce_result)

    result = decorated()

    assert isinstance(result, Ok)
    assert result.value == Err("inner failure")


def test_catches_does_not_swallow_exceptions_from_nested_operations() -> None:
    @catches(ValueError)
    def fail() -> int:
        raise TypeError("not selected")

    with pytest.raises(TypeError, match="not selected"):
        fail()


# ---------------------------------------------------------------------------
# from_optional
# ---------------------------------------------------------------------------


def test_from_optional_with_value() -> None:
    result = from_optional(123, "missing")

    assert result == Ok(123)


def test_from_optional_with_none() -> None:
    value: int | None = None

    result = from_optional(value, "missing")

    assert result == Err("missing")


def test_from_optional_preserves_original_value() -> None:
    original = object()

    result = from_optional(original, "missing")

    assert isinstance(result, Ok)
    assert result.value is original


def test_from_optional_preserves_original_error() -> None:
    original = object()
    value: int | None = None

    result = from_optional(value, original)

    assert isinstance(result, Err)
    assert result.error is original


def test_from_optional_accepts_falsey_values() -> None:
    values: tuple[object, ...] = (
        0,
        False,
        "",
        [],
        {},
        (),
        0.0,
    )

    for value in values:
        result = from_optional(value, "missing")

        assert isinstance(result, Ok)
        assert result.value is value


def test_from_optional_uses_none_not_truthiness() -> None:
    class NoTruthValue:
        def __bool__(self) -> bool:
            raise AssertionError("Truthiness should not be evaluated")

    original = NoTruthValue()

    result = from_optional(original, "missing")

    assert isinstance(result, Ok)
    assert result.value is original


def test_from_optional_accepts_none_as_error_value() -> None:
    value: int | None = None

    result = from_optional(value, None)

    assert isinstance(result, Err)
    assert result.error is None


# ---------------------------------------------------------------------------
# Pattern matching
# ---------------------------------------------------------------------------


def test_pattern_matching() -> None:
    def identify(result: Result[int, str]) -> str:
        match result:
            case Ok(value):
                assert_type(value, int)
                return f"Success: {value}"

            case Err(error):
                assert_type(error, str)
                return f"Failure: {error}"

    assert identify(Ok(123)) == "Success: 123"
    assert identify(Err("failure")) == "Failure: failure"


def test_pattern_matching_preserves_original_objects() -> None:
    original = object()

    result: Result[object, str] = Ok(original)

    match result:
        case Ok(value):
            assert value is original

        case Err(_):
            pytest.fail("Expected Ok")


# ---------------------------------------------------------------------------
# Static type inference
# ---------------------------------------------------------------------------


def test_type_inference_for_variants() -> None:
    success = Ok(123)
    failure = Err("failure")

    assert_type(success, Ok[int])
    assert_type(failure, Err[str])

    assert_type(success.value, int)
    assert_type(failure.error, str)


def test_type_inference_for_unwrap_methods() -> None:
    success = Ok(123)
    failure = Err("failure")

    assert_type(success.unwrap(), int)
    assert_type(success.expect("message"), int)

    assert_type(success.unwrap_or(0), int)
    assert_type(success.unwrap_or("fallback"), int | str)

    assert_type(failure.unwrap_or(0), int)

    assert_type(success.unwrap_or_else(_never_fallback), int | str)
    assert_type(failure.unwrap_or_else(len), int)


def test_type_inference_for_propagate() -> None:
    success = Ok(123)

    assert_type(success.propagate(), int)


def test_type_inference_for_map() -> None:
    success = Ok(123)
    failure = Err("failure")

    assert_type(success.map(str), Result[str, Never])
    assert_type(failure.map(str), Result[str, str])


def test_type_inference_for_map_err() -> None:
    success = Ok(123)
    failure = Err(404)

    assert_type(success.map_err(str), Result[int, str])
    assert_type(failure.map_err(str), Result[Never, str])


def test_type_inference_for_and_then() -> None:
    success = Ok(123)
    failure = Err("failure")

    def transform(value: int) -> Result[str, Never]:
        return Ok(str(value))

    assert_type(
        success.and_then(transform),
        Result[str, Never],
    )

    assert_type(
        failure.and_then(_never_called),
        Result[str, str],
    )


def test_type_inference_for_from_optional() -> None:
    value: int | None = 123

    result = from_optional(value, "missing")

    assert_type(result, Result[int, str])


def test_type_inference_for_handles_propagate() -> None:
    @handles_propagate
    def process(
        result: Result[int, str],
    ) -> Result[int, str]:
        return Ok(result.propagate() + 1)

    assert_type(
        process,
        Callable[[Result[int, str]], Result[int, str]],
    )

    assert_type(
        process(Ok(123)),
        Result[int, str],
    )


def test_type_inference_for_catches() -> None:
    @catches(ValueError)
    def parse(value: str) -> int:
        return int(value)

    assert_type(
        parse,
        Callable[[str], Result[int, ValueError]],
    )

    assert_type(
        parse("123"),
        Result[int, ValueError],
    )


def test_type_inference_for_multiple_caught_exceptions() -> None:
    def parse(value: str | None) -> int:
        if value is None:
            raise TypeError("missing")

        return int(value)

    parser: Callable[
        [str | None],
        Result[int, ValueError | TypeError],
    ] = catches(ValueError, TypeError)(parse)

    assert_type(
        parser(None),
        Result[int, ValueError | TypeError],
    )


def test_type_inference_for_result_union() -> None:
    result: Result[int, str] = Ok(123)

    assert_type(result, Result[int, str])

    if isinstance(result, Ok):
        assert_type(result, Ok[int])
        assert_type(result.value, int)

    elif isinstance(result, Err):
        assert_type(result, Err[str])
        assert_type(result.error, str)
