"""Unit and property tests for SourceTier and ProvenanceTag."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scx.shared_kernel.provenance import ProvenanceTag, SourceTier


class TestSourceTier:
    def test_closed_members_and_integer_values(self) -> None:
        assert list(SourceTier) == [
            SourceTier.AUTHORITATIVE,
            SourceTier.TECHNICAL,
            SourceTier.EXPLANATORY,
        ]
        assert SourceTier.AUTHORITATIVE.value == 1
        assert SourceTier.TECHNICAL.value == 2
        assert SourceTier.EXPLANATORY.value == 3

    @pytest.mark.parametrize(
        ("left", "right", "expected"),
        [
            (SourceTier.AUTHORITATIVE, SourceTier.AUTHORITATIVE, False),
            (SourceTier.AUTHORITATIVE, SourceTier.TECHNICAL, True),
            (SourceTier.AUTHORITATIVE, SourceTier.EXPLANATORY, True),
            (SourceTier.TECHNICAL, SourceTier.AUTHORITATIVE, False),
            (SourceTier.TECHNICAL, SourceTier.TECHNICAL, False),
            (SourceTier.TECHNICAL, SourceTier.EXPLANATORY, True),
            (SourceTier.EXPLANATORY, SourceTier.AUTHORITATIVE, False),
            (SourceTier.EXPLANATORY, SourceTier.TECHNICAL, False),
            (SourceTier.EXPLANATORY, SourceTier.EXPLANATORY, False),
        ],
    )
    def test_outranks_exhaustive_matrix(
        self, left: SourceTier, right: SourceTier, expected: bool
    ) -> None:
        assert left.outranks(right) is expected

    @given(
        a=st.sampled_from(list(SourceTier)),
        b=st.sampled_from(list(SourceTier)),
        c=st.sampled_from(list(SourceTier)),
    )
    def test_outranks_strict_total_order_laws(
        self, a: SourceTier, b: SourceTier, c: SourceTier
    ) -> None:
        # Irreflexivity
        assert a.outranks(a) is False
        # Asymmetry
        if a.outranks(b):
            assert b.outranks(a) is False
        # Transitivity
        if a.outranks(b) and b.outranks(c):
            assert a.outranks(c) is True
        # Connectedness for distinct tiers
        if a != b:
            assert a.outranks(b) or b.outranks(a)


class TestProvenanceTag:
    def test_exact_four_closed_uppercase_members(self) -> None:
        assert list(ProvenanceTag) == [
            ProvenanceTag.CORPUS,
            ProvenanceTag.EXTERNAL_FETCH,
            ProvenanceTag.STRUCTURED_RECORD,
            ProvenanceTag.OPEN,
        ]
        assert {member.name for member in ProvenanceTag} == {
            "CORPUS",
            "EXTERNAL_FETCH",
            "STRUCTURED_RECORD",
            "OPEN",
        }
        assert {member.value for member in ProvenanceTag} == {
            "CORPUS",
            "EXTERNAL_FETCH",
            "STRUCTURED_RECORD",
            "OPEN",
        }

    def test_string_serialization_identity(self) -> None:
        for member in ProvenanceTag:
            assert isinstance(member, str)
            assert str(member) == member.value
            assert member.value == member.value.upper()
