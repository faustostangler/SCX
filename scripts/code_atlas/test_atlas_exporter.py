"""Unit tests for `scripts.code_atlas.atlas_exporter`."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from code_atlas import atlas_exporter
from code_atlas.models import (
    EMPTY_DOC,
    ClassInfo,
    CommitInfo,
    ConstantInfo,
    DocInfo,
    FieldInfo,
    FunctionInfo,
    ModuleSnapshot,
    RepoSnapshot,
    SymbolDelta,
    TestModuleInfo,
    TypeAliasInfo,
)


def _make_doc(summary: str) -> DocInfo:
    """Return a minimal `DocInfo` carrying only a summary line."""
    return DocInfo(summary=summary, args={}, attributes={}, returns="", raises={})


def _make_fn(
    name: str,
    *,
    owner: str | None = None,
    lineno: int = 10,
    end_lineno: int = 12,
    decorators: tuple[str, ...] = (),
    doc_summary: str = "",
    calls: tuple[str, ...] = (),
    raises: tuple[str, ...] = (),
    complexity: int = 1,
) -> FunctionInfo:
    """Build a `FunctionInfo` fixture for exporter unit tests."""
    qname = f"{owner}.{name}" if owner else name
    return FunctionInfo(
        name=name,
        qualified_name=qname,
        is_async=False,
        decorators=decorators,
        signature=f"def {name}() -> None",
        returns="None",
        lineno=lineno,
        end_lineno=end_lineno,
        doc=_make_doc(doc_summary) if doc_summary else EMPTY_DOC,
        calls=calls,
        raises=raises,
        comments=("step comment",),
        complexity=complexity,
        ast_fingerprint=f"fp:{qname}",
    )


def _make_commit(
    sha: str,
    short_sha: str,
    subject: str,
    *,
    parent: str | None = None,
    file_ts: str = "2026-01-01 12-00-00",
    refs: tuple[str, ...] = (),
    changed_files: tuple[tuple[str, str], ...] = (),
) -> CommitInfo:
    """Build a `CommitInfo` fixture for exporter unit tests."""
    return CommitInfo(
        sha=sha,
        short_sha=short_sha,
        parent=parent,
        iso_date="2026-01-01 12:00:00 +0000",
        file_ts=file_ts,
        author="Author",
        subject=subject,
        body="Body text",
        refs=refs,
        changed_files=changed_files,
    )


def test_build_atlas_payload_mismatched_lengths_raises(tmp_path: Path) -> None:
    """Raise ValueError when commits, snapshots, and deltas_list lengths differ."""
    commit = _make_commit("aaa", "aaa", "feat: init")
    snap = RepoSnapshot(rev="aaa", modules={}, tests=(), adr_files=(), spec_files=())
    with pytest.raises(ValueError, match="equal length"):
        atlas_exporter.build_atlas_payload([commit], [snap], [], {}, repo_root=tmp_path)


def test_build_atlas_payload_full_schema_metrics_edges_and_lineage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Export two commits verifying schema keys, cumulative metrics, edges, and lineage."""
    file_reads: list[tuple[str | None, str]] = []
    source_long = "\n".join(f"line_{i} = {i}" for i in range(1, 70))
    source_map: dict[tuple[str | None, str], str] = {
        ("c1", "src/scx/shared_kernel/types.py"): source_long,
        ("c2", "src/scx/shared_kernel/types.py"): source_long,
        ("c2", "src/scx/ingestion/domain/models.py"): (
            "# header\n@dataclass\nclass Entity:\n    def run(self) -> None:\n        return None\n"
        ),
    }

    def fake_read(rev: str | None, repo_path: str) -> str | None:
        file_reads.append((rev, repo_path))
        return source_map.get((rev, repo_path))

    monkeypatch.setattr(atlas_exporter, "read_file_at_rev", fake_read)

    # Commit 1: shared_kernel module + empty undocumented stub in config
    base_cls = ClassInfo(
        name="BaseValue",
        kind="dataclass",
        type_params="",
        bases=(),
        decorators=("@dataclass",),
        lineno=1,
        end_lineno=10,
        doc=_make_doc("Base value object."),
        fields=(FieldInfo(name="id", annotation="str", default=None, doc="ID", lineno=2),),
        enum_members=(),
        methods=(
            _make_fn(
                "validate",
                owner="BaseValue",
                lineno=5,
                end_lineno=60,
                decorators=("@staticmethod",),
                doc_summary="Validate value.",
                raises=("ValueError('bad')",),
                complexity=3,
            ),
        ),
        compositions=(),
        ast_fingerprint="cls:BaseValue",
    )
    helper_fn = _make_fn(
        "helper",
        lineno=2,
        end_lineno=4,
        doc_summary="",
        calls=("BaseValue.validate",),
        complexity=2,
    )
    sk_mod = ModuleSnapshot(
        repo_path="src/scx/shared_kernel/types.py",
        module_name="scx.shared_kernel.types",
        context="shared_kernel",
        layer="shared_kernel",
        loc=70,
        doc="Shared kernel types.",
        exports=("BaseValue",),
        internal_imports=("scx.shared_kernel.types",),
        external_imports=("dataclasses",),
        constants=(ConstantInfo("VERSION", "str", "'1.0'", 1),),
        type_aliases=(TypeAliasInfo("NodeId", "str", 2),),
        classes=(base_cls,),
        functions=(helper_fn,),
    )
    stub_mod = ModuleSnapshot(
        repo_path="src/scx/config/settings.py",
        module_name="scx.config.settings",
        context="config",
        layer="config",
        loc=1,
        doc="",
        exports=(),
        internal_imports=(),
        external_imports=(),
        constants=(),
        type_aliases=(),
        classes=(),
        functions=(),
    )
    doc_stub_mod = ModuleSnapshot(
        repo_path="src/scx/pes_export/__init__.py",
        module_name="scx.pes_export",
        context="pes_export",
        layer="exporter",
        loc=2,
        doc="Exporter package.",
        exports=(),
        internal_imports=(),
        external_imports=(),
        constants=(),
        type_aliases=(),
        classes=(),
        functions=(),
    )
    snap1 = RepoSnapshot(
        rev="c1",
        modules={
            sk_mod.module_name: sk_mod,
            stub_mod.module_name: stub_mod,
            doc_stub_mod.module_name: doc_stub_mod,
        },
        tests=(
            TestModuleInfo(
                repo_path="tests/unit/test_types.py",
                test_count=4,
                test_names=("test_a", "test_b", "test_c", "test_d"),
                imported_modules=("scx.shared_kernel.types",),
            ),
        ),
        adr_files=("docs/adr/ADR-0001.md",),
        spec_files=("docs/specs/SPEC-0001.md",),
    )
    c1 = _make_commit(
        "c1full",
        "c1",
        "feat(kernel): add base types",
        file_ts="2026-01-01 10-00-00",
        refs=("ADR-0001",),
        changed_files=(
            ("A", "src/scx/shared_kernel/types.py"),
            ("A", "src/scx/config/settings.py"),
        ),
    )
    d1 = [
        SymbolDelta("added", "scx.shared_kernel.types", "class", "BaseValue", "Base.", "dataclass"),
        SymbolDelta(
            "added",
            "scx.shared_kernel.types",
            "method",
            "BaseValue.validate",
            "Validate value.",
            "def validate()",
        ),
        SymbolDelta("added", "scx.config.settings", "module", "scx.config.settings", "", "stub"),
    ]

    # Commit 2: modify shared_kernel and add ingestion entity inheriting & composing BaseValue
    entity_cls = ClassInfo(
        name="Entity",
        kind="dataclass",
        type_params="",
        bases=("BaseValue",),
        decorators=("@dataclass",),
        lineno=3,
        end_lineno=5,
        doc=_make_doc("Domain entity."),
        fields=(FieldInfo("base", "BaseValue", None, "Embedded base", 4),),
        enum_members=(),
        methods=(
            _make_fn(
                "run",
                owner="Entity",
                lineno=4,
                end_lineno=5,
                doc_summary="Run entity.",
                calls=("helper",),
                complexity=1,
            ),
        ),
        compositions=(("base", "BaseValue"),),
        ast_fingerprint="cls:Entity",
    )
    ing_mod = ModuleSnapshot(
        repo_path="src/scx/ingestion/domain/models.py",
        module_name="scx.ingestion.domain.models",
        context="ingestion",
        layer="domain",
        loc=10,
        doc="Ingestion models.",
        exports=("Entity",),
        internal_imports=("scx.shared_kernel.types",),
        external_imports=(),
        constants=(),
        type_aliases=(),
        classes=(entity_cls,),
        functions=(),
    )
    snap2 = RepoSnapshot(
        rev="c2",
        modules={
            sk_mod.module_name: sk_mod,
            ing_mod.module_name: ing_mod,
        },
        tests=snap1.tests,
        adr_files=("docs/adr/ADR-0001.md", "docs/adr/ADR-0002.md"),
        spec_files=("docs/specs/SPEC-0001.md",),
    )
    c2 = _make_commit(
        "c2full",
        "c2",
        "refactor: link ingestion to kernel",
        parent="c1full",
        file_ts="2026-01-02 10-00-00",
        refs=("SPEC-0002",),
        changed_files=(
            ("M", "src/scx/shared_kernel/types.py"),
            ("A", "src/scx/ingestion/domain/models.py"),
        ),
    )
    d2 = [
        SymbolDelta(
            "modified",
            "scx.shared_kernel.types",
            "method",
            "BaseValue.validate",
            "Updated validate.",
            "def validate()",
        ),
        SymbolDelta("added", "scx.ingestion.domain.models", "class", "Entity", "Entity.", "dc"),
    ]

    extra_lineage = {
        ("scx.legacy", "func", "old_fn"): {
            "summary": "Legacy function",
            "created_ts": "2025-12-31 00-00-00",
            "created_sha": "0000",
            "last_ts": "2025-12-31 00-00-00",
            "last_sha": "0000",
            "last_subject": "chore: legacy",
            "state": "removed",
        }
    }

    payload = atlas_exporter.build_atlas_payload(
        [c1, c2],
        [snap1, snap2],
        [d1, d2],
        extra_lineage,
        repo_root=tmp_path,
    )

    # Top-level contract
    assert payload["schema_version"] == "1.0"
    assert payload["repo_name"] == "Summa Chrestorum X (SCX)"
    assert payload["repo_root"] == tmp_path.resolve().as_posix()
    assert payload["head_sha"] == "c2"
    assert len(payload["commits"]) == 2

    # Commit 1 assertions: categories, coverage, snippet truncation, caching
    cm1: dict[str, Any] = payload["commits"][0]
    assert cm1["index"] == 0
    assert cm1["category"] == "feat"
    assert cm1["metrics"]["total_symbols"] == 4
    assert cm1["metrics"]["total_tests"] == 4
    assert cm1["metrics"]["added"] == 3

    mods1 = {m["module_name"]: m for m in cm1["modules"]}
    assert mods1["scx.shared_kernel.types"]["zone"] == "Kernel & Contracts"
    assert mods1["scx.shared_kernel.types"]["docstring_coverage"] == round(2 / 3, 3)
    assert mods1["scx.shared_kernel.types"]["churn"] == 1
    assert mods1["scx.shared_kernel.types"]["refs"] == ["ADR-0001"]
    assert mods1["scx.shared_kernel.types"]["mapped_tests"] == [
        {"path": "tests/unit/test_types.py", "count": 4}
    ]
    assert mods1["scx.config.settings"]["zone"] == "Runtime Shell"
    assert mods1["scx.config.settings"]["docstring_coverage"] == 0.0
    assert mods1["scx.pes_export"]["zone"] == "Thin Exporters"
    assert mods1["scx.pes_export"]["docstring_coverage"] == 1.0

    # Snippet must be capped at 45 lines plus truncation comment
    validate_snippet = mods1["scx.shared_kernel.types"]["classes"][0]["methods"][0]["snippet"]
    assert validate_snippet.endswith("\n# ... (truncated)")
    assert len(validate_snippet.splitlines()) == 46

    # Commit 1 read shared_kernel/types.py exactly once even with 2 callables
    assert file_reads.count(("c1", "src/scx/shared_kernel/types.py")) == 1

    # Commit 2 assertions: cumulative churn, refs propagation, cross-context edges
    cm2: dict[str, Any] = payload["commits"][1]
    assert cm2["category"] == "refactor"
    mods2 = {m["module_name"]: m for m in cm2["modules"]}
    assert mods2["scx.shared_kernel.types"]["churn"] == 2
    assert mods2["scx.shared_kernel.types"]["refs"] == ["ADR-0001", "SPEC-0002"]
    assert mods2["scx.shared_kernel.types"]["classes"][0]["churn"] == 2
    assert mods2["scx.ingestion.domain.models"]["zone"] == "Bounded Contexts"
    assert mods2["scx.ingestion.domain.models"]["classes"][0]["churn"] == 1

    ctxs2 = {c["name"]: c for c in cm2["contexts"]}
    assert ctxs2["shared_kernel"]["churn"] == 2
    assert ctxs2["shared_kernel"]["refs"] == ["ADR-0001", "SPEC-0002"]
    assert ctxs2["shared_kernel"]["test_count"] == 4

    edges2 = cm2["edges"]
    assert edges2["context_deps"] == [{"source": "ctx:ingestion", "target": "ctx:shared_kernel"}]
    assert edges2["module_deps"] == [
        {"source": "mod:scx.ingestion.domain.models", "target": "mod:scx.shared_kernel.types"}
    ]
    assert edges2["class_relations"] == [
        {
            "source": "cls:scx.ingestion.domain.models.Entity",
            "target": "cls:scx.shared_kernel.types.BaseValue",
            "kind": "composition",
            "label": "base",
        },
        {
            "source": "cls:scx.ingestion.domain.models.Entity",
            "target": "cls:scx.shared_kernel.types.BaseValue",
            "kind": "inheritance",
            "label": "inherits",
        },
    ]
    assert edges2["call_edges"] == [
        {
            "source": "fn:scx.ingestion.domain.models.Entity.run",
            "target": "fn:scx.shared_kernel.types.helper",
            "kind": "calls",
            "label": "calls",
        },
        {
            "source": "fn:scx.shared_kernel.types.helper",
            "target": "fn:scx.shared_kernel.types.BaseValue.validate",
            "kind": "calls",
            "label": "calls",
        },
    ]
    assert edges2["raise_edges"] == [
        {
            "source": "fn:scx.shared_kernel.types.BaseValue.validate",
            "target": "exc:ValueError",
            "kind": "raises",
            "label": "ValueError",
        }
    ]

    # Lineage ignores module scaffold deltas and preserves history + external entry
    assert "scx.config.settings::module::scx.config.settings" not in payload["lineage"]
    validate_lineage = payload["lineage"]["scx.shared_kernel.types::method::BaseValue.validate"]
    assert validate_lineage["created_index"] == 0
    assert validate_lineage["last_index"] == 1
    assert validate_lineage["state"] == "active"
    assert len(validate_lineage["history"]) == 2
    assert validate_lineage["summary"] == "Updated validate."
    assert payload["lineage"]["scx.legacy::func::old_fn"]["state"] == "removed"


def test_worktree_snapshot_appended_and_write_atlas_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Append synthetic WORKTREE entry and persist valid UTF-8 JSON via write_atlas_json."""
    monkeypatch.setattr(atlas_exporter, "read_file_at_rev", lambda _rev, _path: None)
    wt_snap = RepoSnapshot(rev="WORKTREE", modules={}, tests=(), adr_files=(), spec_files=())
    wt_delta = [SymbolDelta("removed", "scx.a", "func", "gone", "Dropped", "def gone()")]

    payload = atlas_exporter.build_atlas_payload(
        [],
        [],
        [],
        {},
        repo_root=tmp_path,
        worktree_snapshot=wt_snap,
        worktree_deltas=wt_delta,
    )

    assert payload["head_sha"] == "WORKTREE"
    assert len(payload["commits"]) == 1
    wt_entry = payload["commits"][0]
    assert wt_entry["sha"] == "WORKTREE"
    assert wt_entry["short_sha"] == "WORKTREE"
    assert wt_entry["file_ts"] == "WORKTREE"
    assert wt_entry["iso_date"] == "Uncommitted working tree"
    assert wt_entry["author"] == "local"
    assert wt_entry["subject"] == "Working tree (uncommitted changes)"
    assert wt_entry["category"] == "worktree"
    assert wt_entry["metrics"]["removed"] == 1
    assert payload["lineage"]["scx.a::func::gone"]["state"] == "removed"

    out_path = tmp_path / "nested" / "atlas_data.json"
    returned = atlas_exporter.write_atlas_json(payload, out_path)
    assert returned == out_path
    raw = out_path.read_text(encoding="utf-8")
    assert raw.endswith("\n")
    parsed = json.loads(raw)
    assert parsed["schema_version"] == "1.0"
