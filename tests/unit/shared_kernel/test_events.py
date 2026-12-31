"""Unit and property tests for EventEnvelope[T]."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone, tzinfo

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scx.shared_kernel.events import EventEnvelope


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


def _build_envelope(
    *,
    event_id: str = "evt-001",
    event_type: str = "source.retracted",
    schema_version: str = "1.2.3",
    occurred_at: datetime | None = None,
    trace_id: str = "trace-abc",
    idempotency_key: str = "idem-xyz",
    payload: object = None,
) -> EventEnvelope[object]:
    """Build a valid default EventEnvelope with optional field overrides."""

    # Supply deterministic UTC timestamp and payload defaults when omitted
    resolved_occurred_at = (
        datetime(2026, 12, 30, 14, 30, tzinfo=UTC) if occurred_at is None else occurred_at
    )
    resolved_payload = {"doi": "10.1000/xyz"} if payload is None else payload

    # Build canonical EventEnvelope test fixture
    return EventEnvelope(
        event_id=event_id,
        event_type=event_type,
        schema_version=schema_version,
        occurred_at=resolved_occurred_at,
        trace_id=trace_id,
        idempotency_key=idempotency_key,
        payload=resolved_payload,
    )


def _build_envelope_with_field(field_name: str, value: str) -> EventEnvelope[object]:
    """Build an EventEnvelope overriding one named string metadata field."""

    # Dispatch targeted override to exercise one string metadata invariant at a time
    match field_name:
        case "event_id":
            return _build_envelope(event_id=value)
        case "event_type":
            return _build_envelope(event_type=value)
        case "trace_id":
            return _build_envelope(trace_id=value)
        case "idempotency_key":
            return _build_envelope(idempotency_key=value)
        case _:
            raise AssertionError(f"Unexpected field_name: {field_name}")


def _trimmed_non_empty_text() -> st.SearchStrategy[str]:
    """Return a Hypothesis strategy producing non-empty trimmed strings."""
    return st.text(min_size=1, max_size=40).filter(lambda s: s == s.strip() and bool(s))


def _valid_schema_version() -> st.SearchStrategy[str]:
    """Return a Hypothesis strategy producing valid ASCII SemVer strings."""

    # Generate valid ASCII major.minor and major.minor.patch SemVer strings
    major = st.integers(min_value=0, max_value=999)
    minor = st.integers(min_value=0, max_value=999)
    patch = st.one_of(st.none(), st.integers(min_value=0, max_value=999))

    def _format_version(ma: int, mi: int, pa: int | None) -> str:
        """Join generated SemVer integer components into ASCII dotted format."""
        return f"{ma}.{mi}" if pa is None else f"{ma}.{mi}.{pa}"

    # Format as two-part or three-part version depending on optional patch segment
    return st.builds(_format_version, major, minor, patch)


class TestEventEnvelopeConstruction:
    """Construction, timezone handling, immutability, and hashing tests for EventEnvelope."""

    @pytest.mark.parametrize("schema_version", ["0.0", "1.0", "1.2.3", "10.20.30"])
    def test_valid_utc_envelope_preserves_payload(self, schema_version: str) -> None:
        """Verify valid UTC envelopes preserve all metadata fields and payload identity."""

        # Arrange valid payload and timezone-aware UTC occurrence timestamp
        payload = {"key": "value", "count": 3}
        occurred = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)

        # Construct envelope and verify all fields and payload identity are preserved
        envelope = EventEnvelope(
            event_id="evt-1",
            event_type="leaf.compiled",
            schema_version=schema_version,
            occurred_at=occurred,
            trace_id="tr-1",
            idempotency_key="ik-1",
            payload=payload,
        )
        assert envelope.event_id == "evt-1"
        assert envelope.event_type == "leaf.compiled"
        assert envelope.schema_version == schema_version
        assert envelope.occurred_at == occurred
        assert envelope.trace_id == "tr-1"
        assert envelope.idempotency_key == "ik-1"
        assert envelope.payload is payload

    def test_valid_fixed_offset_timezone(self) -> None:
        """Verify fixed-offset timezone-aware timestamps are accepted."""
        brt = timezone(timedelta(hours=-3))
        occurred = datetime(2026, 12, 30, 9, 0, tzinfo=brt)
        envelope = EventEnvelope(
            event_id="evt-brt",
            event_type="leaf.compiled",
            schema_version="2.1",
            occurred_at=occurred,
            trace_id="tr-brt",
            idempotency_key="ik-brt",
            payload=42,
        )
        assert envelope.occurred_at == occurred
        assert envelope.payload == 42

    def test_immutability_slots_and_hashing(self) -> None:
        """Verify equality, hash consistency, slots layout, and frozen immutability."""

        # Construct two structurally identical envelopes
        occurred = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
        first = EventEnvelope(
            event_id="evt-1",
            event_type="leaf.compiled",
            schema_version="1.0",
            occurred_at=occurred,
            trace_id="tr-1",
            idempotency_key="ik-1",
            payload="immutable",
        )
        second = EventEnvelope(
            event_id="evt-1",
            event_type="leaf.compiled",
            schema_version="1.0",
            occurred_at=occurred,
            trace_id="tr-1",
            idempotency_key="ik-1",
            payload="immutable",
        )

        # Verify value equality, hash consistency, and slots-based layout
        assert first == second
        assert hash(first) == hash(second)
        assert not hasattr(first, "__dict__")

        # Confirm frozen dataclass rejects mutation
        field_name = "event_id"
        with pytest.raises(FrozenInstanceError):
            setattr(first, field_name, "evt-2")


class TestEventEnvelopeValidation:
    """Invariant rejection tests for malformed EventEnvelope metadata."""

    @pytest.mark.parametrize(
        "field_name",
        ["event_id", "event_type", "trace_id", "idempotency_key"],
    )
    @pytest.mark.parametrize(
        "bad_value",
        ["", " ", "   ", "\t\n", " leading", "trailing ", " both ", "\tval", "val\n"],
    )
    def test_rejects_blank_or_padded_string_fields(self, field_name: str, bad_value: str) -> None:
        """Reject empty, whitespace-only, or padded string metadata fields."""
        with pytest.raises(
            ValueError,
            match=rf"^{field_name} must be a non-empty trimmed string$",
        ):
            _build_envelope_with_field(field_name, bad_value)

    @pytest.mark.parametrize(
        "bad_version",
        [
            "",
            "   ",
            "v1.0",
            "1",
            "1.",
            ".1",
            "1.0.",
            "1.0.0.0",
            "1.0\n",
            "\n1.0",
            "1.0 ",
            " 1.0",
            "\u0661.\u0660",
            "1.a",
            "a.1",
            "1.2.a",
            "1.2-rc1",
            "1..2",
        ],
    )
    def test_rejects_invalid_schema_version(self, bad_version: str) -> None:
        """Reject non-ASCII or syntactically invalid schema_version strings."""
        with pytest.raises(
            ValueError,
            match=r"^schema_version must match ASCII major\.minor or major\.minor\.patch$",
        ):
            _build_envelope(schema_version=bad_version)

    def test_rejects_naive_occurred_at(self) -> None:
        """Reject naive datetimes lacking tzinfo."""
        with pytest.raises(ValueError, match=r"^occurred_at must be timezone-aware$"):
            _build_envelope(occurred_at=datetime(2026, 12, 30, 14, 30))

    def test_rejects_null_utcoffset_tzinfo(self) -> None:
        """Reject datetimes whose tzinfo returns None from utcoffset()."""
        with pytest.raises(ValueError, match=r"^occurred_at must be timezone-aware$"):
            _build_envelope(occurred_at=datetime(2026, 12, 30, 14, 30, tzinfo=_NullOffsetTzInfo()))


@given(
    event_id=_trimmed_non_empty_text(),
    event_type=_trimmed_non_empty_text(),
    schema_version=_valid_schema_version(),
    offset_minutes=st.integers(min_value=-12 * 60, max_value=14 * 60),
    trace_id=_trimmed_non_empty_text(),
    idempotency_key=_trimmed_non_empty_text(),
    payload=st.integers(),
)
def test_property_valid_envelopes_round_trip(
    event_id: str,
    event_type: str,
    schema_version: str,
    offset_minutes: int,
    trace_id: str,
    idempotency_key: str,
    payload: int,
) -> None:
    """Property test confirming valid generated metadata round-trips losslessly."""

    # Build timezone-aware timestamp from generated minute offset
    tz = timezone(timedelta(minutes=offset_minutes))
    occurred = datetime(2026, 12, 30, 10, 0, tzinfo=tz)

    # Construct envelope and confirm lossless round-trip of key fields
    envelope = EventEnvelope(
        event_id=event_id,
        event_type=event_type,
        schema_version=schema_version,
        occurred_at=occurred,
        trace_id=trace_id,
        idempotency_key=idempotency_key,
        payload=payload,
    )
    assert envelope.payload == payload
    assert envelope.occurred_at == occurred
    assert envelope.schema_version == schema_version
