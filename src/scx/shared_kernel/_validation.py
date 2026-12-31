"""Internal pure validation helpers shared across shared_kernel value objects."""

from __future__ import annotations

from datetime import datetime


def require_trimmed_non_empty(value: str, field_name: str) -> None:
    """Validate that a string is non-empty and has no leading or trailing whitespace.

    Args:
        value: Candidate string to validate.
        field_name: Logical field name included in the error message.

    Raises:
        ValueError: If the string is empty, whitespace-only, or padded with whitespace.
    """

    # Reject empty strings or leading/trailing whitespace padding
    if not value or value != value.strip():
        raise ValueError(f"{field_name} must be a non-empty trimmed string")


def require_aware_datetime(value: datetime, field_name: str) -> None:
    """Validate that a datetime carries a non-null timezone offset.

    Args:
        value: Candidate datetime to validate.
        field_name: Logical field name included in the error message.

    Raises:
        ValueError: If tzinfo is missing or utcoffset() returns None.
    """

    # Require an explicit timezone offset so timestamps remain unambiguous across zones
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")
