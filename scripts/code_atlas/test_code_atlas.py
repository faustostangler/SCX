"""Unit and integration tests for the scripts/code_atlas subsystem."""

from __future__ import annotations

from pathlib import Path

from code_atlas.ast_extractor import (
    _attach_compositions,
    extract_module_snapshot,
    parse_docstring,
)
from code_atlas.diff_engine import diff_snapshots, update_lineage
from code_atlas.git_inspector import format_filename_timestamp
from code_atlas.mermaid_builders import (
    build_behavior_call_graph,
    build_class_diagram,
    build_commit_diff_diagram,
    safe_class_member,
    safe_id,
)
from code_atlas.models import CommitInfo, RepoSnapshot


def test_parse_google_docstring_extracts_all_sections() -> None:
    """Verify parse_docstring extracts summary, Attributes, Args, Returns, and Raises."""
    raw = """Validate event envelope metadata.

    Attributes:
        event_id: Unique identifier.
        trace_id: Distributed correlation id.

    Args:
        value: Input candidate string.

    Returns:
        True when valid.

    Raises:
        ValueError: When input is blank.
    """

    # Parse representative Google-style docstring and assert all extracted sections
    info = parse_docstring(raw)
    assert info.summary == "Validate event envelope metadata."
    assert info.attributes == {
        "event_id": "Unique identifier.",
        "trace_id": "Distributed correlation id.",
    }
    assert info.args == {"value": "Input candidate string."}
    assert info.returns == "True when valid."
    assert info.raises == {"ValueError": "When input is blank."}


def test_extract_module_snapshot_captures_details_calls_raises_and_compositions() -> None:
    """Verify AST extraction captures classes, line ranges, calls, raises, comments, and links."""
    source = '''"""Sample hashing module."""

from dataclasses import dataclass
from ._validation import require_trimmed_non_empty

@dataclass(frozen=True, slots=True)
class Digest:
    """Hex digest wrapper."""
    value: str

    def __post_init__(self) -> None:
        # Ensure lowercase hex
        if not self.value:
            raise ValueError("Digest cannot be empty")

@dataclass(frozen=True, slots=True)
class Bundle:
    """Aggregate of digests."""
    digest: Digest

    @classmethod
    def build(cls, raw: str) -> "Bundle":
        """Build a validated bundle."""
        require_trimmed_non_empty(raw, "raw")
        return cls(digest=Digest(raw))
'''

    # Extract module snapshot from synthetic source fixture (line numbers are asserted below)
    mod = extract_module_snapshot(
        source=source,
        repo_path="src/scx/shared_kernel/sample.py",
        src_root=Path("src/scx"),
        root_pkg="scx",
    )
    assert mod.module_name == "scx.shared_kernel.sample"
    assert mod.context == "shared_kernel"
    assert mod.layer == "shared_kernel"
    assert mod.internal_imports == ("scx.shared_kernel._validation",)
    assert len(mod.classes) == 2

    # Verify class metadata, method complexity, raises, and comment capture
    digest_cls = mod.classes[0]
    assert digest_cls.kind == "dataclass"
    assert digest_cls.lineno == 7
    assert digest_cls.end_lineno >= 14
    post_init = digest_cls.methods[0]
    assert post_init.raises == ("ValueError('Digest cannot be empty')",)
    assert post_init.comments == ("Ensure lowercase hex",)
    assert post_init.complexity == 2

    # Verify classmethod decorator, internal call detection, and composition linking
    bundle_cls = mod.classes[1]
    build_method = bundle_cls.methods[0]
    assert build_method.decorators == ("@classmethod",)
    assert "require_trimmed_non_empty" in build_method.calls

    resolved = _attach_compositions({mod.module_name: mod})
    assert resolved[mod.module_name].classes[1].compositions == (("digest", "Digest"),)


def test_diff_snapshots_and_lineage_tracking() -> None:
    """Verify snapshot diffing detects added/modified functions and updates symbol lineage."""
    src_v1 = '''"""Mod."""
def helper(x: int) -> int:
    """Double input."""
    return x * 2
'''
    src_v2 = '''"""Mod."""
def helper(x: int, factor: int = 2) -> int:
    """Multiply input."""
    return x * factor

def extra() -> str:
    """Return marker."""
    return "ok"
'''

    # Compare two synthetic module versions and assert added/modified function deltas
    m1 = extract_module_snapshot(src_v1, "src/scx/shared_kernel/m.py", Path("src/scx"), "scx")
    m2 = extract_module_snapshot(src_v2, "src/scx/shared_kernel/m.py", Path("src/scx"), "scx")
    snap1 = RepoSnapshot("v1", {m1.module_name: m1}, (), (), ())
    snap2 = RepoSnapshot("v2", {m2.module_name: m2}, (), (), ())

    deltas = diff_snapshots(snap1, snap2)
    assert [(d.change, d.kind, d.symbol) for d in deltas] == [
        ("added", "func", "extra"),
        ("modified", "func", "helper"),
    ]

    # Apply deltas to lineage tracker and confirm active state and commit attribution
    lineage: dict[tuple[str, str, str], dict[str, str]] = {}
    commit = CommitInfo(
        sha="abcdef123456",
        short_sha="abcdef1",
        parent="0000000",
        iso_date="2026-12-30 12:34:56 -0300",
        file_ts=format_filename_timestamp("2026-12-30 12:34:56 -0300"),
        author="Test",
        subject="feat: update m",
        body="",
        refs=(),
        changed_files=(("M", "src/scx/shared_kernel/m.py"),),
    )
    update_lineage(lineage, commit, deltas)
    assert lineage[(m2.module_name, "func", "extra")]["state"] == "active"
    assert lineage[(m2.module_name, "func", "helper")]["last_sha"] == "abcdef1"


def test_mermaid_sanitizers_and_fallback_diff() -> None:
    """Verify Mermaid sanitizers and changed-file fallback diagram for non-AST commits."""

    # Verify identifier and class-member sanitizers strip Mermaid-unsafe tokens
    assert safe_id("", "end") == "n_end"
    assert safe_id("", "123abc") == "n_123abc"

    member = safe_class_member("map(self, fn: Callable[[T], U]) -> 'Ok[U]'")
    assert "'" not in member
    assert "->" not in member
    assert "Callable" in member

    # Verify non-AST commits fall back to changed-file flowchart
    commit = CommitInfo(
        sha="1111111",
        short_sha="1111111",
        parent=None,
        iso_date="2026-12-30 10:00:00 -0300",
        file_ts="2026-12-30 10-00-00",
        author="Test",
        subject="docs: update README",
        body="",
        refs=(),
        changed_files=(("M", "README.md"),),
    )
    snap = RepoSnapshot("1111111", {}, (), (), ())
    diagram = build_commit_diff_diagram(commit, [], None, snap)
    assert "flowchart LR" in diagram
    assert "README.md" in diagram


def test_class_and_behavior_builders_produce_valid_mermaid() -> None:
    """Verify class and behavior Mermaid builders emit expected diagram headers and labels."""
    source = '''"""Test module."""
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Item:
    """Simple item."""
    name: str

    def validate(self) -> None:
        """Validate name."""
        if not self.name:
            raise ValueError("empty")
'''

    # Build snapshot from synthetic dataclass fixture
    mod = extract_module_snapshot(source, "src/scx/shared_kernel/item.py", Path("src/scx"), "scx")
    snap = RepoSnapshot("HEAD", {mod.module_name: mod}, (), (), ())

    # Assert class diagram includes expected Mermaid header and stereotype
    cls_mermaid = build_class_diagram(snap)
    assert cls_mermaid is not None
    assert "classDiagram" in cls_mermaid
    assert "<<dataclass>>" in cls_mermaid

    # Assert behavior call graph includes Mermaid header and raised exception label
    beh_mermaid = build_behavior_call_graph(snap)
    assert beh_mermaid is not None
    assert "flowchart LR" in beh_mermaid
    assert "raises ValueError" in beh_mermaid


def test_format_filename_timestamp() -> None:
    """Verify Git ISO timestamp formatting produces filesystem-safe directory prefixes."""
    assert format_filename_timestamp("2026-12-30 23:47:39 -0300") == "2026-12-30 23-47-39"


def test_write_master_readme_highlights_cockpit_and_json(tmp_path: Path) -> None:
    """Verify master README links atlas.html, atlas_data.json, and uv run commands."""
    from code_atlas.markdown_writers import write_master_readme

    # Emit master README into a temporary directory
    readme = tmp_path / "README.md"
    write_master_readme(readme, "abc1234", commit_count=10, symbol_count=42, test_count=100)
    content = readme.read_text(encoding="utf-8")

    assert "[Interactive 4-Axis Blueprint Cockpit](atlas.html)" in content
    assert "[Canonical Temporal AST JSON](atlas_data.json)" in content
    assert "uv run --no-sync python scripts/run_code_atlas.py sync" in content
    assert "uv run --no-sync python scripts/run_code_atlas.py rebuild" in content


def test_cli_help_and_open_missing_file(tmp_path: Path) -> None:
    """Verify Typer CLI exposes expected subcommands and errors cleanly if atlas.html is absent."""
    from typer.testing import CliRunner

    import run_code_atlas

    runner = CliRunner()

    # Check top-level help lists migrated subcommands without argparse text
    help_result = runner.invoke(run_code_atlas.app, ["--help"])
    assert help_result.exit_code == 0
    for cmd in ("sync", "rebuild", "diff", "open", "watch", "install-hook"):
        assert cmd in help_result.output

    # Check open exits non-zero when atlas.html does not exist yet
    open_result = runner.invoke(run_code_atlas.app, ["open", "--out-dir", str(tmp_path)])
    assert open_result.exit_code == 1
    assert "Missing cockpit file" in open_result.output
