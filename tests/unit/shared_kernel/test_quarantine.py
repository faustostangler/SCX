"""Unit and property tests for QuarantineRecord."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone, tzinfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scx.shared_kernel.quarantine import QuarantineRecord


class _NullOffsetTzInfo(tzinfo):
    """Custom tzinfo returning None from utcoffset() to test edge-case awareness checks."""

    def utcoffset(self, dt: datetime | None) -> timedelta | None:
        """Return None to simulate an unanchored tzinfo object."""
        return None

    def dst(self, dt: datetime | None) -> timedelta | None:
        """Return None indicating no daylight saving offset."""
        return None

    def tzname(self, dt: datetime | None) -> str | None:
        """Return synthetic timezone label for diagnostics."""
        return "NULL"


def _build_record(
    *,
    gate_name: str = "shacl_closed_world",
    artifact_id: str = "urn:scx:leaf:001",
    reason_code: str = "MISSING_SOURCE_TIER",
    details: str = "Claim lacks mandatory authority tier annotation.",
    recorded_at: datetime | None = None,
) -> QuarantineRecord:
    """Build a valid default QuarantineRecord with optional field overrides."""

    # Supply deterministic UTC timestamp when omitted
    resolved_recorded_at = (
        datetime(2026, 12, 30, 16, 0, tzinfo=UTC) if recorded_at is None else recorded_at
    )

    # Build canonical QuarantineRecord test fixture
    return QuarantineRecord(
        gate_name=gate_name,
        artifact_id=artifact_id,
        reason_code=reason_code,
        details=details,
        recorded_at=resolved_recorded_at,
    )


def _build_record_with_field(field_name: str, value: str) -> QuarantineRecord:
    """Build a QuarantineRecord overriding one named string audit field."""

    # Dispatch targeted override to exercise one string metadata invariant at a time
    match field_name:
        case "gate_name":
            return _build_record(gate_name=value)
        case "artifact_id":
            return _build_record(artifact_id=value)
        case "reason_code":
            return _build_record(reason_code=value)
        case "details":
            return _build_record(details=value)
        case _:
            raise AssertionError(f"Unexpected field_name: {field_name}")


def _trimmed_non_empty_text() -> st.SearchStrategy[str]:
    """Return a Hypothesis strategy producing non-empty trimmed strings."""
    return st.text(min_size=1, max_size=40).filter(lambda s: s == s.strip() and bool(s))


class TestQuarantineRecordConstruction:
    """Construction, timezone handling, immutability, and hashing tests for QuarantineRecord."""

    def test_valid_utc_record(self) -> None:
        """Verify valid UTC quarantine records preserve all audit fields verbatim."""
        recorded = datetime(2026, 12, 30, 16, 0, tzinfo=UTC)
        record = QuarantineRecord(
            gate_name="shacl_closed_world",
            artifact_id="urn:scx:leaf:001",
            reason_code="MISSING_SOURCE_TIER",
            details="Claim lacks mandatory authority tier annotation.",
            recorded_at=recorded,
        )
        assert record.gate_name == "shacl_closed_world"
        assert record.artifact_id == "urn:scx:leaf:001"
        assert record.reason_code == "MISSING_SOURCE_TIER"
        assert record.details == "Claim lacks mandatory authority tier annotation."
        assert record.recorded_at == recorded

    def test_valid_fixed_offset_timezone(self) -> None:
        """Verify fixed-offset timezone-aware timestamps are accepted."""
        brt = timezone(timedelta(hours=-3))
        recorded = datetime(2026, 12, 30, 13, 0, tzinfo=brt)
        record = QuarantineRecord(
            gate_name="phi_egress_guard",
            artifact_id="doc-42",
            reason_code="PHI_DETECTED",
            details="Potential patient identifier detected.",
            recorded_at=recorded,
        )
        assert record.recorded_at == recorded

    def test_immutability_slots_and_hashing(self) -> None:
        """Verify equality, hash consistency, slots layout, and frozen immutability."""

        # Construct two structurally identical quarantine records
        recorded = datetime(2026, 12, 30, 16, 0, tzinfo=UTC)
        first = QuarantineRecord(
            gate_name="shacl",
            artifact_id="art-1",
            reason_code="ERR",
            details="detail",
            recorded_at=recorded,
        )
        second = QuarantineRecord(
            gate_name="shacl",
            artifact_id="art-1",
            reason_code="ERR",
            details="detail",
            recorded_at=recorded,
        )

        # Verify value equality, hash consistency, and slots-based layout
        assert first == second
        assert hash(first) == hash(second)
        assert not hasattr(first, "__dict__")

        # Confirm frozen dataclass rejects field mutation
        field_name = "gate_name"
        with pytest.raises(FrozenInstanceError):
            setattr(first, field_name, "other")


class TestQuarantineRecordValidation:
    """Invariant rejection tests for malformed QuarantineRecord audit fields."""

    @pytest.mark.parametrize(
        "field_name",
        ["gate_name", "artifact_id", "reason_code", "details"],
    )
    @pytest.mark.parametrize(
        "bad_value",
        ["", " ", "   ", "\t\n", " leading", "trailing ", " both ", "\tval", "val\n"],
    )
    def test_rejects_blank_or_padded_string_fields(self, field_name: str, bad_value: str) -> None:
        """Reject empty, whitespace-only, or padded string audit fields."""
        with pytest.raises(
            ValueError,
            match=rf"^{field_name} must be a non-empty trimmed string$",
        ):
            _build_record_with_field(field_name, bad_value)

    def test_rejects_naive_recorded_at(self) -> None:
        """Reject naive datetimes lacking tzinfo."""
        with pytest.raises(ValueError, match=r"^recorded_at must be timezone-aware$"):
            QuarantineRecord(
                gate_name="shacl",
                artifact_id="art-1",
                reason_code="ERR",
                details="detail",
                recorded_at=datetime(2026, 12, 30, 16, 0),
            )

    def test_rejects_null_utcoffset_tzinfo(self) -> None:
        """Reject datetimes whose tzinfo returns None from utcoffset()."""
        with pytest.raises(ValueError, match=r"^recorded_at must be timezone-aware$"):
            QuarantineRecord(
                gate_name="shacl",
                artifact_id="art-1",
                reason_code="ERR",
                details="detail",
                recorded_at=datetime(2026, 12, 30, 16, 0, tzinfo=_NullOffsetTzInfo()),
            )


@given(
    gate_name=_trimmed_non_empty_text(),
    artifact_id=_trimmed_non_empty_text(),
    reason_code=_trimmed_non_empty_text(),
    details=_trimmed_non_empty_text(),
    offset_minutes=st.integers(min_value=-12 * 60, max_value=14 * 60),
)
def test_property_valid_records_succeed(
    gate_name: str,
    artifact_id: str,
    reason_code: str,
    details: str,
    offset_minutes: int,
) -> None:
    """Property test confirming valid generated audit fields construct cleanly."""

    # Build timezone-aware timestamp from generated minute offset
    tz = timezone(timedelta(minutes=offset_minutes))
    recorded = datetime(2026, 12, 30, 10, 0, tzinfo=tz)

    # Construct record and confirm all metadata fields round-trip verbatim
    record = QuarantineRecord(
        gate_name=gate_name,
        artifact_id=artifact_id,
        reason_code=reason_code,
        details=details,
        recorded_at=recorded,
    )
    assert record.gate_name == gate_name
    assert record.artifact_id == artifact_id
    assert record.reason_code == reason_code
    assert record.details == details
    assert record.recorded_at == recorded
