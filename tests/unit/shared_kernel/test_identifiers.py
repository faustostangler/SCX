"""Classical unit and Hypothesis property tests for scx.shared_kernel.identifiers."""

import re
from dataclasses import FrozenInstanceError

import pytest
from hypothesis import given
from hypothesis import strategies as st

from scx.shared_kernel.identifiers import DomainProfileId

_VALID_SLUG_RE = re.compile(r"[a-z][a-z0-9_-]{1,63}", re.ASCII)


@pytest.mark.parametrize(
    "slug",
    [
        "ab",
        "ophthalmology_refraction",
        "dre-br-2026",
        "a" + "0" * 63,
        "z9_-",
    ],
)
def test_domain_profile_id_accepts_valid_slugs(slug: str) -> None:
    profile_id = DomainProfileId(slug)
    assert profile_id.value == slug
    assert str(profile_id) == slug
    assert profile_id == DomainProfileId(slug)
    assert hash(profile_id) == hash(DomainProfileId(slug))

    field_name = "value"
    with pytest.raises(FrozenInstanceError):
        setattr(profile_id, field_name, "other")


@pytest.mark.parametrize(
    "slug",
    [
        "",
        "a",
        "a" * 65,
        "1abc",
        "_abc",
        "-abc",
        "Ophthalmology",
        "ophthA",
        "../escape",
        "a..b",
        "a/b",
        "a\\b",
        "a b",
        " ophth",
        "ophth ",
        "ophth\n",
        "\nophth",
        "ophth\x00",
        "caf\u00e9",
        "a\u0660",
    ],
)
def test_domain_profile_id_rejects_invalid_slugs(slug: str) -> None:
    with pytest.raises(
        ValueError,
        match=r"^DomainProfileId must match \[a-z\]\[a-z0-9_-\]\{1,63\} \(ASCII\)$",
    ):
        DomainProfileId(slug)


@given(candidate=st.text())
def test_property_domain_profile_id_matches_ascii_regex(candidate: str) -> None:
    if _VALID_SLUG_RE.fullmatch(candidate) is not None:
        pid = DomainProfileId(candidate)
        assert pid.value == candidate
        assert str(pid) == candidate
    else:
        with pytest.raises(
            ValueError,
            match=r"^DomainProfileId must match \[a-z\]\[a-z0-9_-\]\{1,63\} \(ASCII\)$",
        ):
            DomainProfileId(candidate)


@given(candidate=st.from_regex(r"[a-z][a-z0-9_-]{1,63}", fullmatch=True))
def test_property_domain_profile_id_accepts_generated_valid_slugs(candidate: str) -> None:
    pid = DomainProfileId(candidate)
    assert pid.value == candidate
    assert str(pid) == candidate
