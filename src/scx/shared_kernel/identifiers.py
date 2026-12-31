"""Filesystem-safe domain namespace identifier value objects."""

import re
from dataclasses import dataclass

_DOMAIN_PROFILE_ID_PATTERN = re.compile(r"[a-z][a-z0-9_-]{1,63}", re.ASCII)


@dataclass(frozen=True, slots=True)
class DomainProfileId:
    """Validated lowercase ASCII slug safe for isolated data/<x_id>/ paths."""

    value: str

    def __post_init__(self) -> None:
        """Validate that value matches [a-z][a-z0-9_-]{1,63} strictly in ASCII."""
        if _DOMAIN_PROFILE_ID_PATTERN.fullmatch(self.value) is None:
            raise ValueError("DomainProfileId must match [a-z][a-z0-9_-]{1,63} (ASCII)")

    def __str__(self) -> str:
        """Return the canonical identifier string."""
        return self.value
