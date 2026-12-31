"""Immutable cross-context event envelope value object.

Provides the shared `EventEnvelope[T]` wrapper for domain and integration events
across Bounded Contexts. Depends only on the standard library and internal
`scx.shared_kernel._validation` helpers, with no import side effects.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from scx.shared_kernel._validation import require_aware_datetime, require_trimmed_non_empty

_SCHEMA_VERSION_RE = re.compile(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", re.ASCII)


@dataclass(frozen=True, slots=True)
class EventEnvelope[T]:
    """Immutable metadata wrapper for typed cross-context domain and integration events.

    Enforces at construction that all string metadata fields are non-empty and
    trimmed, `schema_version` matches ASCII SemVer (`major.minor` or
    `major.minor.patch`), and `occurred_at` carries a valid timezone offset.
    Parameterized generically over payload type `T` as a frozen slotted dataclass.

    Attributes:
        event_id: Non-empty trimmed unique identifier for the event instance.
        event_type: Non-empty trimmed logical event name.
        schema_version: ASCII SemVer string in major.minor or major.minor.patch form.
        occurred_at: Timezone-aware timestamp when the event occurred.
        trace_id: Non-empty trimmed correlation identifier for distributed tracing.
        idempotency_key: Non-empty trimmed key enabling safe consumer deduplication.
        payload: Typed event payload preserved verbatim.
    """

    event_id: str
    event_type: str
    schema_version: str
    occurred_at: datetime
    trace_id: str
    idempotency_key: str
    payload: T

    def __post_init__(self) -> None:
        """Enforce all EventEnvelope metadata invariants immediately after construction.

        Raises:
            ValueError: If any string metadata field is blank or whitespace-padded,
                `schema_version` fails ASCII SemVer validation, or `occurred_at`
                lacks a concrete timezone offset.
        """

        # Validate event identity and logical type metadata
        require_trimmed_non_empty(self.event_id, "event_id")
        require_trimmed_non_empty(self.event_type, "event_type")

        # Enforce ASCII SemVer format for contract evolution safety
        if _SCHEMA_VERSION_RE.fullmatch(self.schema_version) is None:
            raise ValueError("schema_version must match ASCII major.minor or major.minor.patch")

        # Require timezone-aware occurrence time for deterministic ordering
        require_aware_datetime(self.occurred_at, "occurred_at")

        # Validate correlation and idempotency keys for consumer deduplication
        require_trimmed_non_empty(self.trace_id, "trace_id")
        require_trimmed_non_empty(self.idempotency_key, "idempotency_key")
