"""Immutable quarantine record value object for gate rejection auditing."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from scx.shared_kernel._validation import require_aware_datetime, require_trimmed_non_empty


@dataclass(frozen=True, slots=True)
class QuarantineRecord:
    """Immutable record describing an artifact rejected by a validation or policy gate.

    Attributes:
        gate_name: Non-empty trimmed name of the gate that quarantined the artifact.
        artifact_id: Non-empty trimmed identifier of the quarantined artifact.
        reason_code: Non-empty trimmed machine-readable rejection code.
        details: Non-empty trimmed human-readable explanation of the rejection.
        recorded_at: Timezone-aware timestamp when the quarantine record was created.
    """

    gate_name: str
    artifact_id: str
    reason_code: str
    details: str
    recorded_at: datetime

    def __post_init__(self) -> None:
        require_trimmed_non_empty(self.gate_name, "gate_name")
        require_trimmed_non_empty(self.artifact_id, "artifact_id")
        require_trimmed_non_empty(self.reason_code, "reason_code")
        require_trimmed_non_empty(self.details, "details")
        require_aware_datetime(self.recorded_at, "recorded_at")
