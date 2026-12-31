"""Zero-dependency typed `Result[T, E]` error algebra for SCX.

Exposes the immutable `Ok[T]` and `Err[E]` variants along with the PEP 695 union
type alias `Result[T, E]` for explicit domain error propagation across Use Cases.
Depends only on Python standard library typing and dataclasses, with no import
side effects.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Never


@dataclass(frozen=True, slots=True)
class Ok[T]:
    """Success variant of `Result[T, E]` carrying a typed value.

    Frozen slotted generic value object representing a successful computation
    that short-circuits `map_err` and transforms values through `map`.

    Attributes:
        value: Wrapped success payload of type `T`.
    """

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
        """Raise `ValueError` unconditionally because an `Ok` variant holds no error.

        Raises:
            ValueError: Always raised with a representation of the wrapped value.
        """
        raise ValueError(f"Called unwrap_err() on Ok({self.value!r})")

    def map[U](self, fn: Callable[[T], U]) -> "Ok[U]":
        """Apply `fn` to the wrapped value and return a new `Ok` variant.

        Args:
            fn: Pure transformation function receiving `self.value`.

        Returns:
            New `Ok[U]` wrapping `fn(self.value)`.
        """
        return Ok(fn(self.value))

    def map_err[F](self, fn: Callable[[Never], F]) -> "Ok[T]":
        """Return self unchanged without invoking fn."""
        return self


@dataclass(frozen=True, slots=True)
class Err[E]:
    """Failure variant of `Result[T, E]` carrying a typed error.

    Frozen slotted generic value object representing a failed computation that
    short-circuits `map` and transforms errors through `map_err`.

    Attributes:
        error: Wrapped domain or infrastructure error of type `E`.
    """

    error: E

    def is_ok(self) -> bool:
        """Return False because this variant represents failure."""
        return False

    def is_err(self) -> bool:
        """Return True because this variant represents failure."""
        return True

    def unwrap(self) -> Never:
        """Raise `ValueError` unconditionally because an `Err` variant holds no value.

        Raises:
            ValueError: Always raised with a representation of the wrapped error.
        """
        raise ValueError(f"Called unwrap() on Err({self.error!r})")

    def unwrap_err(self) -> E:
        """Return the wrapped error value."""
        return self.error

    def map[U](self, fn: Callable[[Never], U]) -> "Err[E]":
        """Return self unchanged without invoking fn."""
        return self

    def map_err[F](self, fn: Callable[[E], F]) -> "Err[F]":
        """Apply `fn` to the wrapped error and return a new `Err` variant.

        Args:
            fn: Pure error transformation function receiving `self.error`.

        Returns:
            New `Err[F]` wrapping `fn(self.error)`.
        """
        return Err(fn(self.error))


type Result[T, E] = Ok[T] | Err[E]
