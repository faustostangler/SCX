"""Shared Kernel — minimal immutable Value Objects shared across Bounded Contexts."""

from scx.shared_kernel.events import EventEnvelope
from scx.shared_kernel.hashing import ContentHash, LeafDigests
from scx.shared_kernel.identifiers import DomainProfileId
from scx.shared_kernel.provenance import ProvenanceTag, SourceTier
from scx.shared_kernel.quarantine import QuarantineRecord
from scx.shared_kernel.result import Err, Ok, Result

__all__ = [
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
