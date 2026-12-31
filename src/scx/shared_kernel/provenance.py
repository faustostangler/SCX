"""Source authority tiers and closed provenance classification tags."""

from __future__ import annotations

from enum import IntEnum, StrEnum


class SourceTier(IntEnum):
    """Epistemic authority ranking where lower integer values denote higher authority."""

    AUTHORITATIVE = 1
    TECHNICAL = 2
    EXPLANATORY = 3

    def outranks(self, other: SourceTier) -> bool:
        """Return whether this tier holds strictly higher epistemic authority than other.

        Args:
            other: Tier to compare against.

        Returns:
            True when this tier strictly outranks other (1 > 2 > 3).
        """
        return int(self) < int(other)


class ProvenanceTag(StrEnum):
    """Closed vocabulary classifying the origin channel of an epistemic item."""

    CORPUS = "CORPUS"
    EXTERNAL_FETCH = "EXTERNAL_FETCH"
    STRUCTURED_RECORD = "STRUCTURED_RECORD"
    OPEN = "OPEN"
