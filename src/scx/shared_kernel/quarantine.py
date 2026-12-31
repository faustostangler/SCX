"""Immutable quarantine record value object for gate rejection auditing.

Exposes `QuarantineRecord` to capture structured rejection evidence whenever an
artifact fails a validation or policy gate. Depends only on the standard library
and `scx.shared_kernel._validation`, with no import side effects.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from scx.shared_kernel._validation import require_aware_datetime, require_trimmed_non_empty


@dataclass(frozen=True, slots=True)
class QuarantineRecord:
    """Immutable record describing an artifact rejected by a validation or policy gate.

    Frozen slotted value object guaranteeing at construction that all text audit
    fields are non-empty and trimmed, and that `recorded_at` carries a concrete
    timezone offset.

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
        """Enforce trimmed audit metadata and timezone-aware timestamp invariants.

        Raises:
            ValueError: If any string audit field is blank or whitespace-padded,
                or if `recorded_at` lacks a concrete timezone offset.
        """

        # Validate trimmed gate, artifact, and rejection metadata fields
        require_trimmed_non_empty(self.gate_name, "gate_name")
        require_trimmed_non_empty(self.artifact_id, "artifact_id")
        require_trimmed_non_empty(self.reason_code, "reason_code")
        require_trimmed_non_empty(self.details, "details")

        # Require timezone-aware quarantine timestamp for audit ordering
        require_aware_datetime(self.recorded_at, "recorded_at")
