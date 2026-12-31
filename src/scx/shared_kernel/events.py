"""Immutable cross-context event envelope value object."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

from scx.shared_kernel._validation import require_aware_datetime, require_trimmed_non_empty

_SCHEMA_VERSION_RE = re.compile(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", re.ASCII)


@dataclass(frozen=True, slots=True)
class EventEnvelope[T]:
    """Immutable metadata wrapper for typed cross-context domain and integration events.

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
        require_trimmed_non_empty(self.event_id, "event_id")
        require_trimmed_non_empty(self.event_type, "event_type")
        if _SCHEMA_VERSION_RE.fullmatch(self.schema_version) is None:
            raise ValueError("schema_version must match ASCII major.minor or major.minor.patch")
        require_aware_datetime(self.occurred_at, "occurred_at")
        require_trimmed_non_empty(self.trace_id, "trace_id")
        require_trimmed_non_empty(self.idempotency_key, "idempotency_key")
