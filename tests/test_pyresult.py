import inspect
import pytest
from dataclasses import FrozenInstanceError

from pyconstructs.pyresult import (
    Ok,
    Err,
    Result,
    UnwrapError,
    PropagateError,
    handles_propagate,
    catches,
    from_optional,
)


class TestConstruction:
    def test_ok_value(self):
        assert Ok(42).value == 42

    def test_err_error(self):
        assert Err("bad").error == "bad"

    def test_ok_none(self):
        assert Ok(None).value is None

    def test_err_none(self):
        assert Err(None).error is None

    def test_err_requires_arg(self):
        with pytest.raises(TypeError):
            Err()


class TestImmutability:
    def test_ok_frozen(self):
        with pytest.raises(FrozenInstanceError):
            Ok(1).value = 2

    def test_err_frozen(self):
        with pytest.raises(FrozenInstanceError):
            Err("a").error = "b"


class TestEquality:
    def test_ok_eq(self):
        assert Ok(1) == Ok(1)

    def test_err_eq(self):
        assert Err("a") == Err("a")

    def test_ok_ne_err(self):
        assert Ok(1) != Err(1)

    def test_ok_ne_ok(self):
        assert Ok(1) != Ok(2)


class TestRepr:
    def test_ok_repr(self):
        assert repr(Ok(42)) == "Ok(value=42)"

    def test_err_repr(self):
        assert repr(Err("bad")) == "Err(error='bad')"


class TestInspection:
    def test_ok_is_ok(self):
        assert Ok(1).is_ok() and not Ok(1).is_err()

    def test_err_is_err(self):
        assert Err("x").is_err() and not Err("x").is_ok()


class TestUnwrap:
    def test_unwrap_ok(self):
        assert Ok(42).unwrap() == 42

    def test_unwrap_err(self):
        with pytest.raises(UnwrapError):
            Err("bad").unwrap()


class TestExpect:
    def test_expect_ok(self):
        assert Ok(42).expect("x") == 42

    def test_expect_err(self):
        with pytest.raises(UnwrapError, match="custom"):
            Err("bad").expect("custom")


class TestUnwrapOr:
    def test_unwrap_or_ok(self):
        assert Ok(42).unwrap_or(0) == 42

    def test_unwrap_or_err(self):
        assert Err("bad").unwrap_or(0) == 0

    def test_unwrap_or_eager(self):
        calls = []

        def d():
            calls.append(1)
            return 0

        Ok(42).unwrap_or(d())
        assert len(calls) == 1


class TestUnwrapOrElse:
    def test_unwrap_or_else_ok(self):
        Ok(42).unwrap_or_else(lambda e: pytest.fail("called"))

    def test_unwrap_or_else_err(self):
        assert Err("bad").unwrap_or_else(len) == 3

    def test_unwrap_or_else_lazy(self):
        calls = []
        Ok(42).unwrap_or_else(lambda e: calls.append(e))
        assert calls == []


class TestPropagate:
    def test_propagate_ok(self):
        assert Ok(42).propagate() == 42

    def test_propagate_err(self):
        with pytest.raises(PropagateError) as ei:
            Err("bad").propagate()
        assert ei.value.error == "bad"


class TestMap:
    def test_map_ok(self):
        assert Ok(2).map(lambda x: x * 2) == Ok(4)

    def test_map_err_returns_self(self):
        e = Err("bad")
        assert e.map(lambda x: x * 2) is e


class TestMapErr:
    def test_map_err_ok_returns_self(self):
        o = Ok(1)
        assert o.map_err(str.upper) is o

    def test_map_err_err(self):
        assert Err("bad").map_err(str.upper) == Err("BAD")


class TestAndThen:
    def test_and_then_ok(self):
        assert Ok(2).and_then(lambda x: Ok(x * 2)) == Ok(4)

    def test_and_then_ok_to_err(self):
        assert Ok(2).and_then(lambda x: Err("nope")) == Err("nope")

    def test_and_then_err_short_circuits(self):
        calls = []
        e = Err("bad")
        e.and_then(lambda x: calls.append(x) or Ok(x))
        assert calls == []


class TestHandlesPropagate:
    def test_ok_passthrough(self):
        @handles_propagate
        def f():
            return Ok(42)

        assert f() == Ok(42)

    def test_propagate_ok(self):
        @handles_propagate
        def f():
            return Ok(Ok(42).propagate() + 1)

        assert f() == Ok(43)

    def test_propagate_err(self):
        @handles_propagate
        def f():
            return Ok(Err("bad").propagate())

        assert f() == Err("bad")

    def test_other_exceptions_pass(self):
        @handles_propagate
        def f():
            raise ValueError("x")

        with pytest.raises(ValueError):
            f()

    def test_preserves_signature(self):
        @handles_propagate
        def f(a, b, *, c=1):
            return Ok(a + b + c)

        assert "c" in inspect.signature(f).parameters


class TestCatches:
    def test_ok(self):
        @catches(ValueError)
        def f():
            return 42

        assert f() == Ok(42)

    def test_catches_listed(self):
        @catches(ValueError)
        def f():
            raise ValueError("v")

        r = f()
        assert r.is_err() and isinstance(r.error, ValueError)

    def test_unlisted_passes(self):
        @catches(ValueError)
        def f():
            raise TypeError("t")

        with pytest.raises(TypeError):
            f()

    def test_multiple(self):
        @catches(ValueError, TypeError)
        def f(x):
            raise ValueError("v") if x else TypeError("t")

        assert isinstance(f(1).error, ValueError)
        assert isinstance(f(0).error, TypeError)


class TestFromOptional:
    def test_none(self):
        assert from_optional(None, "missing") == Err("missing")

    def test_value(self):
        assert from_optional(42, "missing") == Ok(42)

    def test_falsy_values_ok(self):
        for v in (0, "", False, [], {}):
            assert from_optional(v, "x") == Ok(v)


class TestPatternMatching:
    def test_match_ok(self):
        match Ok(42):
            case Ok(v):
                assert v == 42
            case _:
                pytest.fail("no match")

    def test_match_err(self):
        match Err("bad"):
            case Err(e):
                assert e == "bad"
            case _:
                pytest.fail("no match")

    def test_err_match_args(self):
        assert Err.__match_args__ == ("error",)


class TestChaining:
    def test_map_chain(self):
        assert Ok(2).map(lambda x: x * 2).map(lambda x: x + 1) == Ok(5)

    def test_short_circuit(self):
        called = []
        Err("bad").map(lambda x: called.append(x)).and_then(lambda x: called.append(x))
        assert called == []


class TestDocstrings:
    def test_all_public_methods_documented(self):
        for name in [
            "is_ok",
            "is_err",
            "unwrap",
            "expect",
            "unwrap_or",
            "unwrap_or_else",
            "propagate",
            "map",
            "map_err",
            "and_then",
        ]:
            assert getattr(Ok(1), name).__doc__, f"{name} missing docstring"

    def test_ok_docstring_clean(self):
        assert "pyconstructs" not in Ok.__doc__

    def test_err_docstring_clean(self):
        assert "pyconstructs" not in Err.__doc__
