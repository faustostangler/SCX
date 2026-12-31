"""Classical unit and Hypothesis property tests for scx.shared_kernel.hashing."""

import hashlib
import unicodedata
from dataclasses import FrozenInstanceError

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scx.shared_kernel.hashing import ContentHash, LeafDigests

_VALID_HEX = "0123456789abcdef" * 4


def test_content_hash_accepts_lowercase_64_ascii_hex() -> None:
    """Verify valid 64-char lowercase ASCII hex digests are immutable and hashable."""

    # Verify value equality, string representation, and hashability
    digest = ContentHash(_VALID_HEX)
    assert digest.value == _VALID_HEX
    assert str(digest) == _VALID_HEX
    assert digest == ContentHash(_VALID_HEX)
    assert hash(digest) == hash(ContentHash(_VALID_HEX))

    # Confirm frozen dataclass rejects field reassignment
    field_name = "value"
    with pytest.raises(FrozenInstanceError):
        setattr(digest, field_name, "a" * 64)


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "a" * 63,
        "a" * 65,
        "A" * 64,
        "a" * 63 + "F",
        "g" * 64,
        "a" * 64 + "\n",
        "\n" + "a" * 64,
        " " + "a" * 64,
        "a" * 64 + " ",
        "a" * 63 + "\u0660",
    ],
)
def test_content_hash_rejects_invalid_strings(raw: str) -> None:
    """Reject malformed, uppercase, padded, or non-ASCII hex digest candidates."""
    with pytest.raises(
        ValueError,
        match=r"^ContentHash must be 64 lowercase ASCII hexadecimal characters$",
    ):
        ContentHash(raw)


def test_content_hash_from_text_applies_nfkc_normalization() -> None:
    """Verify NFKC-equivalent Unicode strings hash to identical ContentHash values."""

    # Compare ligature and decomposed accent against canonical composed text
    ligature_decomposed = "\ufb01le cafe\u0301"
    canonical = "file caf\u00e9"

    h1 = ContentHash.from_text(ligature_decomposed)
    h2 = ContentHash.from_text(canonical)

    # Confirm both inputs collapse to the canonical UTF-8 SHA-256 digest
    expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    assert h1 == h2
    assert h1.value == expected


def test_content_hash_from_bytes_matches_sha256() -> None:
    """Verify raw byte hashing matches hashlib.sha256 hexdigest."""
    payload = b"\x00scx-binary-payload\xff"
    digest = ContentHash.from_bytes(payload)
    assert digest.value == hashlib.sha256(payload).hexdigest()


def test_content_hash_from_parts_is_injective_and_rejects_empty() -> None:
    """Verify length-prefixed framing prevents boundary collisions and rejects empty input."""

    # Reject empty part tuples
    with pytest.raises(
        ValueError,
        match=r"^ContentHash\.from_parts\(\) requires at least one part$",
    ):
        ContentHash.from_parts()

    # Confirm boundary shifts produce distinct digests
    h_ab_c = ContentHash.from_parts("ab", "c")
    h_a_bc = ContentHash.from_parts("a", "bc")
    assert h_ab_c != h_a_bc

    # Verify exact frame format: <byte_len>:<utf8_nfkc_bytes>;
    expected_ab_c = hashlib.sha256(b"2:ab;1:c;").hexdigest()
    assert h_ab_c.value == expected_ab_c

    # Verify NFKC normalization and UTF-8 byte length (not char length)
    h_nfkc = ContentHash.from_parts("\ufb01", "cafe\u0301")
    h_canon = ContentHash.from_parts("fi", "caf\u00e9")
    assert h_nfkc == h_canon
    assert h_nfkc.value == hashlib.sha256(b"2:fi;5:caf\xc3\xa9;").hexdigest()


def test_leaf_digests_from_components_and_layer_isolation() -> None:
    """Verify LeafDigests determinism, immutability, and per-layer sensitivity."""

    # Seed distinct digests for each compilation layer
    prose = ContentHash.from_text("prose-v1")
    claims = ContentHash.from_text("claims-v1")
    rdf = ContentHash.from_text("rdf-v1")

    # Verify deterministic equality and expected composite leaf_hash
    d1 = LeafDigests.from_components(
        prose_hash=prose,
        claims_hash=claims,
        rdf_hash=rdf,
        ontology_version="1.0.0",
        rules_version="2.0.0",
    )
    d1_repeat = LeafDigests.from_components(
        prose_hash=prose,
        claims_hash=claims,
        rdf_hash=rdf,
        ontology_version="1.0.0",
        rules_version="2.0.0",
    )
    assert d1 == d1_repeat
    assert d1.prose_hash == prose
    assert d1.claims_hash == claims
    assert d1.rdf_hash == rdf
    assert d1.leaf_hash == ContentHash.from_parts(
        prose.value,
        claims.value,
        rdf.value,
        "1.0.0",
        "2.0.0",
    )

    # Confirm LeafDigests rejects mutation of composite digest
    field_name = "leaf_hash"
    with pytest.raises(FrozenInstanceError):
        setattr(d1, field_name, prose)

    # Mutating prose_hash changes leaf_hash while preserving claims_hash and rdf_hash
    d_prose = LeafDigests.from_components(
        prose_hash=ContentHash.from_text("prose-v2"),
        claims_hash=claims,
        rdf_hash=rdf,
        ontology_version="1.0.0",
        rules_version="2.0.0",
    )
    assert d_prose.claims_hash == d1.claims_hash
    assert d_prose.rdf_hash == d1.rdf_hash
    assert d_prose.leaf_hash != d1.leaf_hash

    # Confirm changes to claims, RDF, ontology version, or rules version invalidate leaf_hash
    d_claims = LeafDigests.from_components(
        prose_hash=prose,
        claims_hash=ContentHash.from_text("claims-v2"),
        rdf_hash=rdf,
        ontology_version="1.0.0",
        rules_version="2.0.0",
    )
    assert d_claims.leaf_hash != d1.leaf_hash

    d_rdf = LeafDigests.from_components(
        prose_hash=prose,
        claims_hash=claims,
        rdf_hash=ContentHash.from_text("rdf-v2"),
        ontology_version="1.0.0",
        rules_version="2.0.0",
    )
    assert d_rdf.leaf_hash != d1.leaf_hash

    d_ont = LeafDigests.from_components(
        prose_hash=prose,
        claims_hash=claims,
        rdf_hash=rdf,
        ontology_version="1.0.1",
        rules_version="2.0.0",
    )
    assert d_ont.leaf_hash != d1.leaf_hash

    d_rules = LeafDigests.from_components(
        prose_hash=prose,
        claims_hash=claims,
        rdf_hash=rdf,
        ontology_version="1.0.0",
        rules_version="2.0.1",
    )
    assert d_rules.leaf_hash != d1.leaf_hash


@pytest.mark.parametrize("bad_version", ["", " ", "\t", "\n", " 1.0", "1.0 ", "1.0\n"])
def test_leaf_digests_rejects_blank_or_padded_versions(bad_version: str) -> None:
    """Reject blank or whitespace-padded ontology_version and rules_version strings."""
    h = ContentHash.from_text("seed")

    # Reject invalid ontology_version
    with pytest.raises(
        ValueError,
        match="ontology_version must be a non-empty trimmed string",
    ):
        LeafDigests.from_components(
            prose_hash=h,
            claims_hash=h,
            rdf_hash=h,
            ontology_version=bad_version,
            rules_version="1.0.0",
        )

    # Reject invalid rules_version
    with pytest.raises(
        ValueError,
        match="rules_version must be a non-empty trimmed string",
    ):
        LeafDigests.from_components(
            prose_hash=h,
            claims_hash=h,
            rdf_hash=h,
            ontology_version="1.0.0",
            rules_version=bad_version,
        )


@given(text=st.text())
def test_property_from_text_nfkc_idempotent(text: str) -> None:
    """Property test confirming NFKC normalization idempotency in from_text."""
    h1 = ContentHash.from_text(text)
    h2 = ContentHash.from_text(unicodedata.normalize("NFKC", text))
    assert h1 == h2
    assert len(h1.value) == 64


@given(data=st.binary())
def test_property_from_bytes_matches_sha256(data: bytes) -> None:
    """Property test confirming deterministic SHA-256 parity in from_bytes."""
    h = ContentHash.from_bytes(data)
    assert h == ContentHash.from_bytes(data)
    assert h.value == hashlib.sha256(data).hexdigest()


@given(
    p1=st.lists(st.text(), min_size=1, max_size=5),
    p2=st.lists(st.text(), min_size=1, max_size=5),
)
def test_property_from_parts_injective(p1: list[str], p2: list[str]) -> None:
    """Property test confirming injectivity of from_parts over NFKC-normalized sequences."""

    # Compare NFKC-normalized input tuples to distinguish equivalence from collisions
    norm1 = tuple(unicodedata.normalize("NFKC", item) for item in p1)
    norm2 = tuple(unicodedata.normalize("NFKC", item) for item in p2)
    h1 = ContentHash.from_parts(*p1)
    h2 = ContentHash.from_parts(*p2)

    # Assert equality iff normalized part sequences match exactly
    if norm1 == norm2:
        assert h1 == h2
    else:
        assert h1 != h2
