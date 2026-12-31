"""Filesystem-safe domain namespace identifier value objects.

Exposes `DomainProfileId` for isolating per-domain workspaces under
`data/<x_id>/`. Depends only on Python standard library modules (`dataclasses`,
`re`) with no import side effects.
"""

import re
from dataclasses import dataclass

_DOMAIN_PROFILE_ID_PATTERN = re.compile(r"[a-z][a-z0-9_-]{1,63}", re.ASCII)


@dataclass(frozen=True, slots=True)
class DomainProfileId:
    """Validated lowercase ASCII slug safe for isolated `data/<x_id>/` paths.

    Frozen slotted value object enforcing `[a-z][a-z0-9_-]{1,63}` in strict ASCII
    at construction so path traversal and locale-dependent characters are
    unrepresentable.

    Attributes:
        value: Canonical lowercase ASCII domain profile slug (2 to 64 characters).
    """

    value: str

    def __post_init__(self) -> None:
        """Enforce the strict ASCII slug invariant on `value`.

        Raises:
            ValueError: If `value` does not match `[a-z][a-z0-9_-]{1,63}` in ASCII.
        """

        # Enforce lowercase ASCII slug safe for isolated filesystem namespace paths
        if _DOMAIN_PROFILE_ID_PATTERN.fullmatch(self.value) is None:
            raise ValueError("DomainProfileId must match [a-z][a-z0-9_-]{1,63} (ASCII)")

    def __str__(self) -> str:
        """Return the canonical identifier string."""
        return self.value
