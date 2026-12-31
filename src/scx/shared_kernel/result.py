"""Zero-dependency typed Result[T, E] error algebra for SCX."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Never


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """Success variant carrying a typed value."""

    value: T

    def is_ok(self) -> bool:
        """Return True because this variant represents success."""
        return True

    def is_err(self) -> bool:
        """Return False because this variant represents success."""
        return False

    def unwrap(self) -> T:
        """Return the wrapped success value."""
        return self.value

    def unwrap_err(self) -> Never:
        """Raise ValueError because an Ok variant holds no error."""
        raise ValueError(f"Called unwrap_err() on Ok({self.value!r})")

    def map[U](self, fn: Callable[[T], U]) -> "Ok[U]":
        """Apply fn to the wrapped value and return a new Ok."""
        return Ok(fn(self.value))

    def map_err[F](self, fn: Callable[[Never], F]) -> "Ok[T]":
        """Return self unchanged without invoking fn."""
        return self


@dataclass(frozen=True, slots=True)
class Err[E]:
    """Failure variant carrying a typed error."""

    error: E

    def is_ok(self) -> bool:
        """Return False because this variant represents failure."""
        return False

    def is_err(self) -> bool:
        """Return True because this variant represents failure."""
        return True

    def unwrap(self) -> Never:
        """Raise ValueError because an Err variant holds no success value."""
        raise ValueError(f"Called unwrap() on Err({self.error!r})")

    def unwrap_err(self) -> E:
        """Return the wrapped error value."""
        return self.error

    def map[U](self, fn: Callable[[Never], U]) -> "Err[E]":
        """Return self unchanged without invoking fn."""
        return self

    def map_err[F](self, fn: Callable[[E], F]) -> "Err[F]":
        """Apply fn to the wrapped error and return a new Err."""
        return Err(fn(self.error))


type Result[T, E] = Ok[T] | Err[E]
