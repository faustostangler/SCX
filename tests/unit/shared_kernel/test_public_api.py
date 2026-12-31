"""Public API surface tests for scx.shared_kernel (SPEC-0002 Scenario 9)."""

import scx.shared_kernel
from scx.shared_kernel import (
    ContentHash,
    DomainProfileId,
    Err,
    EventEnvelope,
    LeafDigests,
    Ok,
    ProvenanceTag,
    QuarantineRecord,
    Result,
    SourceTier,
)
from scx.shared_kernel.events import EventEnvelope as EventsEventEnvelope
from scx.shared_kernel.hashing import ContentHash as HashingContentHash
from scx.shared_kernel.hashing import LeafDigests as HashingLeafDigests
from scx.shared_kernel.identifiers import DomainProfileId as IdentifiersDomainProfileId
from scx.shared_kernel.provenance import ProvenanceTag as ProvenanceProvenanceTag
from scx.shared_kernel.provenance import SourceTier as ProvenanceSourceTier
from scx.shared_kernel.quarantine import QuarantineRecord as QuarantineQuarantineRecord
from scx.shared_kernel.result import Err as ResultErr
from scx.shared_kernel.result import Ok as ResultOk
from scx.shared_kernel.result import Result as ResultTypeAlias

_EXPECTED_ALL = [
    "ContentHash",
    "DomainProfileId",
    "Err",
    "EventEnvelope",
    "LeafDigests",
    "Ok",
    "ProvenanceTag",
    "QuarantineRecord",
    "Result",
    "SourceTier",
]


def test_shared_kernel_all_matches_exact_sorted_surface() -> None:
    """Verify scx.shared_kernel.__all__ matches the exact sorted public symbol list."""
    assert scx.shared_kernel.__all__ == _EXPECTED_ALL
    assert scx.shared_kernel.__all__ == sorted(_EXPECTED_ALL)


def test_shared_kernel_exports_match_defining_modules() -> None:
    """Verify every re-exported symbol binds identically to its defining module object."""
    assert ContentHash is HashingContentHash
    assert DomainProfileId is IdentifiersDomainProfileId
    assert Err is ResultErr
    assert EventEnvelope is EventsEventEnvelope
    assert LeafDigests is HashingLeafDigests
    assert Ok is ResultOk
    assert ProvenanceTag is ProvenanceProvenanceTag
    assert QuarantineRecord is QuarantineQuarantineRecord
    assert Result is ResultTypeAlias
    assert SourceTier is ProvenanceSourceTier


def test_shared_kernel_does_not_export_private_validation_helpers() -> None:
    """Verify internal validation helpers remain excluded from scx.shared_kernel.__all__."""
    assert "require_trimmed_non_empty" not in scx.shared_kernel.__all__
    assert "require_aware_datetime" not in scx.shared_kernel.__all__
