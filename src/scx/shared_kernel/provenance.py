"""Source authority tiers and closed provenance classification tags.

Exposes `SourceTier` and `ProvenanceTag` enums used across epistemic Bounded
Contexts to rank source authority and classify origin channels. Depends only on
Python standard library `enum`, with no import side effects.
"""

from __future__ import annotations

from enum import IntEnum, StrEnum


class SourceTier(IntEnum):
    """Epistemic authority ranking where lower integer values denote higher authority.

    Subclasses `enum.IntEnum` with a closed three-tier total order:
    `AUTHORITATIVE (1) > TECHNICAL (2) > EXPLANATORY (3)`.

    Attributes:
        AUTHORITATIVE: Highest authority tier (rank `1`), e.g., primary norms or guidelines.
        TECHNICAL: Intermediate authority tier (rank `2`), e.g., peer-reviewed or technical docs.
        EXPLANATORY: Lowest authority tier (rank `3`), e.g., didactic or secondary summaries.
    """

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

        # Lower integer rank denotes strictly higher epistemic authority (1 > 2 > 3)
        return int(self) < int(other)


class ProvenanceTag(StrEnum):
    """Closed uppercase vocabulary classifying the origin channel of an epistemic item.

    Subclasses `enum.StrEnum` so member values serialize directly as canonical
    uppercase strings.

    Attributes:
        CORPUS: Originated from the curated local domain corpus.
        EXTERNAL_FETCH: Retrieved dynamically from an external network source.
        STRUCTURED_RECORD: Imported from a structured database or tabular feed.
        OPEN: General ungrounded or open-domain knowledge.
    """

    CORPUS = "CORPUS"
    EXTERNAL_FETCH = "EXTERNAL_FETCH"
    STRUCTURED_RECORD = "STRUCTURED_RECORD"
    OPEN = "OPEN"
