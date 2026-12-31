"""Classical unit and Hypothesis property tests for scx.shared_kernel.result."""

from dataclasses import FrozenInstanceError

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scx.shared_kernel.result import Err, Ok, Result


def _classify(res: Result[int, str]) -> str:
    match res:
        case Ok(value):
            return f"ok:{value}"
        case Err(error):
            return f"err:{error}"


def test_ok_behavior_and_combinators() -> None:
    res: Result[int, str] = Ok(42)

    assert res.is_ok() is True
    assert res.is_err() is False
    assert res.unwrap() == 42
    assert res.map(lambda x: x + 1) == Ok(43)
    assert res.map_err(str.upper) == Ok(42)
    assert _classify(res) == "ok:42"

    with pytest.raises(ValueError, match=r"Called unwrap_err\(\) on Ok\(42\)"):
        res.unwrap_err()


def test_err_behavior_and_combinators() -> None:
    res: Result[int, str] = Err("invalid_profile")

    assert res.is_ok() is False
    assert res.is_err() is True
    assert res.unwrap_err() == "invalid_profile"
    assert res.map(lambda x: x + 1) == Err("invalid_profile")
    assert res.map_err(str.upper) == Err("INVALID_PROFILE")
    assert _classify(res) == "err:invalid_profile"

    with pytest.raises(ValueError, match=r"Called unwrap\(\) on Err\('invalid_profile'\)"):
        res.unwrap()


def test_map_err_on_ok_does_not_invoke_callback() -> None:
    called = False

    def fail_if_called(error: str) -> str:
        nonlocal called
        called = True
        return error.upper()

    res: Result[int, str] = Ok(7)
    mapped = res.map_err(fail_if_called)

    assert mapped == Ok(7)
    assert called is False


def test_map_on_err_does_not_invoke_callback() -> None:
    called = False

    def fail_if_called(value: int) -> int:
        nonlocal called
        called = True
        return value * 2

    res: Result[int, str] = Err("boom")
    mapped = res.map(fail_if_called)

    assert mapped == Err("boom")
    assert called is False


def test_result_variants_are_frozen_hashable_and_comparable() -> None:
    ok_a: Result[int, str] = Ok(10)
    ok_b: Result[int, str] = Ok(10)
    err_a: Result[int, str] = Err("bad")
    err_b: Result[int, str] = Err("bad")

    assert ok_a == ok_b
    assert err_a == err_b
    assert ok_a != Ok(11)
    assert err_a != Err("other")
    assert ok_a != err_a
    assert hash(ok_a) == hash(ok_b)
    assert hash(err_a) == hash(err_b)
    assert len({ok_a, ok_b, err_a, err_b}) == 2

    for target, field_name, new_value in ((ok_a, "value", 99), (err_a, "error", "changed")):
        with pytest.raises(FrozenInstanceError):
            setattr(target, field_name, new_value)


@given(value=st.integers())
def test_property_ok_laws(value: int) -> None:
    ok: Result[int, str] = Ok(value)
    assert ok.is_ok() is True
    assert ok.is_err() is False
    assert ok.is_ok() != ok.is_err()
    assert ok.unwrap() == value
    assert ok.map(lambda v: v) == Ok(value)
    assert ok.map(lambda v: v + 1) == Ok(value + 1)
    assert ok.map_err(str.upper) == Ok(value)


@given(error=st.text())
def test_property_err_laws(error: str) -> None:
    err: Result[int, str] = Err(error)
    assert err.is_ok() is False
    assert err.is_err() is True
    assert err.is_ok() != err.is_err()
    assert err.unwrap_err() == error
    assert err.map(lambda v: v + 1) == Err(error)
    assert err.map_err(lambda e: e) == Err(error)
    assert err.map_err(str.upper) == Err(error.upper())
