"""Deterministic SHA-256 content hashing and leaf digest value objects.

Exposes `ContentHash` and `LeafDigests` for content-addressed epistemic artifacts
and layer-segregated leaf recompilation. Depends only on Python standard library
modules (`hashlib`, `re`, `unicodedata`) and `scx.shared_kernel._validation`,
with no import side effects.
"""

import hashlib
import re
import unicodedata
from dataclasses import dataclass

from scx.shared_kernel._validation import require_trimmed_non_empty

_HEX_64_PATTERN = re.compile(r"[0-9a-f]{64}", re.ASCII)


@dataclass(frozen=True, slots=True)
class ContentHash:
    """Validated lowercase 64-character ASCII hexadecimal SHA-256 digest.

    Frozen slotted value object guaranteeing that `value` always holds an exact
    64-character lowercase ASCII hexadecimal string.

    Attributes:
        value: Canonical 64-character lowercase ASCII SHA-256 hex digest.
    """

    value: str

    def __post_init__(self) -> None:
        """Enforce the 64-character lowercase ASCII hexadecimal invariant on `value`.

        Raises:
            ValueError: If `value` does not match `[0-9a-f]{64}` strictly in ASCII.
        """

        # Enforce strict 64-character lowercase ASCII SHA-256 hex digest invariant
        if _HEX_64_PATTERN.fullmatch(self.value) is None:
            raise ValueError("ContentHash must be 64 lowercase ASCII hexadecimal characters")

    @classmethod
    def from_text(cls, text: str) -> "ContentHash":
        """Hash text after NFKC Unicode normalization and UTF-8 encoding.

        Args:
            text: Arbitrary Unicode string to normalize and hash.

        Returns:
            Deterministic `ContentHash` invariant under NFKC-equivalent forms.
        """

        # Normalize Unicode representation so equivalent glyphs hash identically
        encoded = unicodedata.normalize("NFKC", text).encode("utf-8")

        # Delegate canonical bytes to SHA-256 hashing
        return cls.from_bytes(encoded)

    @classmethod
    def from_bytes(cls, data: bytes) -> "ContentHash":
        """Hash raw bytes using SHA-256."""
        return cls(hashlib.sha256(data).hexdigest())

    @classmethod
    def from_parts(cls, *parts: str) -> "ContentHash":
        """Hash one or more text parts using injective length-prefixed framing.

        Each part is NFKC-normalized, UTF-8 encoded, and framed as
        `<byte_len>:<utf8_bytes>;` in O(n) total byte length to prevent boundary
        ambiguity collisions across part splits.

        Args:
            *parts: One or more text fragments to hash in sequence.

        Returns:
            Composite `ContentHash` uniquely identifying the normalized part tuple.

        Raises:
            ValueError: If no parts are supplied.
        """

        # Reject empty part tuples to avoid ambiguous blank-input digests
        if not parts:
            raise ValueError("ContentHash.from_parts() requires at least one part")

        # Prefix each NFKC-normalized part with its UTF-8 byte length for injective framing
        frames: list[bytes] = []
        for part in parts:
            encoded = unicodedata.normalize("NFKC", part).encode("utf-8")
            frames.append(f"{len(encoded)}:".encode("ascii") + encoded + b";")

        # Compute composite SHA-256 digest over concatenated frames
        return cls.from_bytes(b"".join(frames))

    def __str__(self) -> str:
        """Return the canonical lowercase hex digest string."""
        return self.value


@dataclass(frozen=True, slots=True)
class LeafDigests:
    """Layer-segregated content digests for deterministic leaf recompilation.

    Frozen slotted value object pairing per-layer SHA-256 digests (`prose_hash`,
    `claims_hash`, `rdf_hash`) with their composite `leaf_hash`. Prefer
    `from_components` to guarantee `leaf_hash` stays derived from component digests
    and ontology/rules versions.

    Attributes:
        prose_hash: Digest of the normalized prose layer.
        claims_hash: Digest of the extracted epistemic claims layer.
        rdf_hash: Digest of the serialized RDF knowledge-graph layer.
        leaf_hash: Composite digest over all layer digests and compiler versions.
    """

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
        """Construct `LeafDigests` after validating versions and deriving `leaf_hash`.

        Args:
            prose_hash: Content digest of the prose layer.
            claims_hash: Content digest of the claims layer.
            rdf_hash: Content digest of the RDF layer.
            ontology_version: Non-empty trimmed ontology version identifier.
            rules_version: Non-empty trimmed compilation rules version identifier.

        Returns:
            Immutable `LeafDigests` whose `leaf_hash` binds all layer digests and
            version identifiers via injective framing.

        Raises:
            ValueError: If `ontology_version` or `rules_version` is empty or
                padded with leading/trailing whitespace.
        """

        # Validate ontology and rules versions before deriving the composite digest
        require_trimmed_non_empty(ontology_version, "ontology_version")
        require_trimmed_non_empty(rules_version, "rules_version")

        # Derive layer-segregated leaf_hash via injective length-prefixed framing
        leaf_hash = ContentHash.from_parts(
            prose_hash.value,
            claims_hash.value,
            rdf_hash.value,
            ontology_version,
            rules_version,
        )

        # Construct immutable LeafDigests value object
        return cls(
            prose_hash=prose_hash,
            claims_hash=claims_hash,
            rdf_hash=rdf_hash,
            leaf_hash=leaf_hash,
        )
