"""Deterministic SHA-256 content hashing and leaf digest value objects."""

import hashlib
import re
import unicodedata
from dataclasses import dataclass

_HEX_64_PATTERN = re.compile(r"[0-9a-f]{64}", re.ASCII)


def _require_trimmed_non_blank(value: str, field_name: str) -> str:
    if not value or value != value.strip():
        raise ValueError(f"{field_name} must be a non-blank trimmed string")
    return value


@dataclass(frozen=True, slots=True)
class ContentHash:
    """Validated lowercase 64-character ASCII hexadecimal SHA-256 digest."""

    value: str

    def __post_init__(self) -> None:
        """Validate that value is strictly 64 lowercase ASCII hex characters."""
        if _HEX_64_PATTERN.fullmatch(self.value) is None:
            raise ValueError("ContentHash must be 64 lowercase ASCII hexadecimal characters")

    @classmethod
    def from_text(cls, text: str) -> "ContentHash":
        """Hash text after NFKC Unicode normalization and UTF-8 encoding."""
        encoded = unicodedata.normalize("NFKC", text).encode("utf-8")
        return cls.from_bytes(encoded)

    @classmethod
    def from_bytes(cls, data: bytes) -> "ContentHash":
        """Hash raw bytes using SHA-256."""
        return cls(hashlib.sha256(data).hexdigest())

    @classmethod
    def from_parts(cls, *parts: str) -> "ContentHash":
        """Hash one or more text parts using injective length-prefixed framing."""
        if not parts:
            raise ValueError("ContentHash.from_parts() requires at least one part")
        frames: list[bytes] = []
        for part in parts:
            encoded = unicodedata.normalize("NFKC", part).encode("utf-8")
            frames.append(f"{len(encoded)}:".encode("ascii") + encoded + b";")
        return cls.from_bytes(b"".join(frames))

    def __str__(self) -> str:
        """Return the canonical lowercase hex digest string."""
        return self.value


@dataclass(frozen=True, slots=True)
class LeafDigests:
    """Layer-segregated content digests for deterministic leaf recompilation."""

    prose_hash: ContentHash
    claims_hash: ContentHash
    rdf_hash: ContentHash
    leaf_hash: ContentHash

    @classmethod
    def from_components(
        cls,
        *,
        prose_hash: ContentHash,
        claims_hash: ContentHash,
        rdf_hash: ContentHash,
        ontology_version: str,
        rules_version: str,
    ) -> "LeafDigests":
        """Construct LeafDigests after validating versions and deriving leaf_hash."""
        clean_ontology = _require_trimmed_non_blank(ontology_version, "ontology_version")
        clean_rules = _require_trimmed_non_blank(rules_version, "rules_version")
        leaf_hash = ContentHash.from_parts(
            prose_hash.value,
            claims_hash.value,
            rdf_hash.value,
            clean_ontology,
            clean_rules,
        )
        return cls(
            prose_hash=prose_hash,
            claims_hash=claims_hash,
            rdf_hash=rdf_hash,
            leaf_hash=leaf_hash,
        )
