"""Temporal JSON data exporter for the SCX Code Atlas interactive cockpit.

Serializes chronological Git commits, AST repository snapshots, structural
symbol deltas, cumulative churn/ref metrics, source snippets, architectural
edges, and symbol lineage histories into a deterministic `schema_version: "1.0"`
JSON payload. Depends on Python standard library modules plus `.git_inspector`
and `.models`. Exposes `build_atlas_payload` and `write_atlas_json` with no
import side effects.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .git_inspector import read_file_at_rev
from .models import (
    ClassInfo,
    CommitInfo,
    FunctionInfo,
    ModuleSnapshot,
    RepoSnapshot,
    SymbolDelta,
)

SCHEMA_VERSION = "1.0"
_ROOT_PKG = "scx"
_MAX_SNIPPET_LINES = 45
_CONVENTIONAL_PREFIX_RE = re.compile(
    r"^(feat|docs|test|chore|refactor|fix)(?:\([^)]*\))?!?\s*:",
    re.IGNORECASE,
)


def _classify_zone(context: str) -> str:
    """Classify a bounded context into its Hub-and-Spoke architectural zone.

    Matches the exact zone mapping used in `mermaid_builders.py`.

    Args:
        context: Bounded context or top-level namespace identifier.

    Returns:
        Zone label string (`Kernel & Contracts`, `Thin Exporters`,
        `Runtime Shell`, or `Bounded Contexts`).
    """

    # Match shared kernel, contracts, thin exporters, and runtime shell before contexts
    if context in {"shared_kernel", "contracts"}:
        return "Kernel & Contracts"
    if context in {"pes_export", "compendium_export"}:
        return "Thin Exporters"
    if context in {"config", "presentation", _ROOT_PKG}:
        return "Runtime Shell"
    return "Bounded Contexts"


def _classify_commit_category(sha: str, subject: str) -> str:
    """Derive Conventional Commit category label from commit SHA and subject.

    Args:
        sha: Commit hash or `"WORKTREE"` sentinel.
        subject: Commit subject line.

    Returns:
        One of `feat`, `docs`, `test`, `chore`, `refactor`, `fix`, `worktree`,
        or `other`.
    """

    # Mark synthetic working-tree snapshot explicitly before checking message prefixes
    if sha == "WORKTREE":
        return "worktree"

    match = _CONVENTIONAL_PREFIX_RE.match(subject.strip())
    if match:
        return match.group(1).lower()
    return "other"


def _extract_snippet(
    source_cache: dict[tuple[str, str], str | None],
    rev: str,
    repo_path: str,
    lineno: int,
    end_lineno: int,
    decorator_count: int,
) -> str:
    """Extract capped source code snippet for a function or method.

    Reads file content at most once per `(rev, repo_path)` pair via `source_cache`.

    Args:
        source_cache: Mutable memoization map keyed by `(rev, repo_path)`.
        rev: Git commit SHA or `"WORKTREE"` sentinel.
        repo_path: Repository-relative POSIX path to the module file.
        lineno: 1-based starting line number of the `def`/`async def` node.
        end_lineno: 1-based ending line number of the callable node.
        decorator_count: Number of decorators attached to the callable.

    Returns:
        Extracted source lines capped at 45 lines with truncation marker when
        longer, or an empty string if the file cannot be read.
    """

    # Fetch and cache source text for the revision/path pair to avoid repeated git calls
    cache_key = (rev, repo_path)
    if cache_key not in source_cache:
        source_cache[cache_key] = read_file_at_rev(rev, repo_path)
    source = source_cache[cache_key]
    if source is None:
        return ""

    # Slice inclusive decorator-to-end range and cap oversized snippets
    lines = source.splitlines()
    start_idx = max(1, lineno - decorator_count) - 1
    end_idx = min(len(lines), max(lineno, end_lineno))
    snippet_lines = lines[start_idx:end_idx]
    if len(snippet_lines) > _MAX_SNIPPET_LINES:
        return "\n".join(snippet_lines[:_MAX_SNIPPET_LINES]) + "\n# ... (truncated)"
    return "\n".join(snippet_lines)


def _compute_docstring_coverage(mod: ModuleSnapshot) -> float:
    """Compute fraction of documented classes, methods, and functions in a module.

    Returns `1.0` when a module has no classes/callables but defines a module
    docstring, and `0.0` for an undocumented empty stub.

    Args:
        mod: Extracted module snapshot.

    Returns:
        Coverage ratio in `[0.0, 1.0]` rounded to 3 decimal places.
    """

    # Count total and documented classes, methods, and module-level functions
    total_items = len(mod.classes) + len(mod.functions)
    doc_items = sum(1 for c in mod.classes if c.doc.summary) + sum(
        1 for f in mod.functions if f.doc.summary
    )
    for cls in mod.classes:
        total_items += len(cls.methods)
        doc_items += sum(1 for m in cls.methods if m.doc.summary)

    # Apply empty-module fallback based on module-level docstring presence
    if total_items == 0:
        return 1.0 if mod.doc else 0.0
    return round(doc_items / total_items, 3)


def _serialize_callable(
    fn: FunctionInfo,
    module_name: str,
    rev: str,
    repo_path: str,
    source_cache: dict[tuple[str, str], str | None],
) -> dict[str, Any]:
    """Serialize a `FunctionInfo` record with its real source snippet.

    Args:
        fn: Extracted function or method metadata.
        module_name: Dotted module name owning the callable.
        rev: Git commit SHA or `"WORKTREE"` sentinel.
        repo_path: Repository-relative POSIX path to the owning module.
        source_cache: Mutable memoization map for revision file reads.

    Returns:
        JSON-ready dictionary matching the Atlas callable schema.
    """

    # Attach source snippet extracted from the matching Git revision or worktree
    snippet = _extract_snippet(
        source_cache=source_cache,
        rev=rev,
        repo_path=repo_path,
        lineno=fn.lineno,
        end_lineno=fn.end_lineno,
        decorator_count=len(fn.decorators),
    )
    return {
        "id": f"fn:{module_name}.{fn.qualified_name}",
        "name": fn.name,
        "qualified_name": fn.qualified_name,
        "is_async": fn.is_async,
        "decorators": list(fn.decorators),
        "signature": fn.signature,
        "returns": fn.returns,
        "lineno": fn.lineno,
        "end_lineno": fn.end_lineno,
        "doc_summary": fn.doc.summary,
        "doc_args": dict(fn.doc.args),
        "doc_returns": fn.doc.returns,
        "doc_raises": dict(fn.doc.raises),
        "calls": list(fn.calls),
        "raises": list(fn.raises),
        "comments": list(fn.comments),
        "complexity": fn.complexity,
        "snippet": snippet,
    }


def _serialize_class(
    cls: ClassInfo,
    module_name: str,
    rev: str,
    repo_path: str,
    churn: int,
    source_cache: dict[tuple[str, str], str | None],
) -> dict[str, Any]:
    """Serialize a `ClassInfo` record including fields, enums, compositions, and methods.

    Args:
        cls: Extracted class metadata.
        module_name: Dotted module name owning the class.
        rev: Git commit SHA or `"WORKTREE"` sentinel.
        repo_path: Repository-relative POSIX path to the owning module.
        churn: Cumulative commit touch count for this class.
        source_cache: Mutable memoization map for revision file reads.

    Returns:
        JSON-ready dictionary matching the Atlas class schema.
    """

    # Serialize methods with revision-matched snippets alongside structural members
    methods = [
        _serialize_callable(method, module_name, rev, repo_path, source_cache)
        for method in cls.methods
    ]
    return {
        "id": f"cls:{module_name}.{cls.name}",
        "name": cls.name,
        "kind": cls.kind,
        "type_params": cls.type_params,
        "bases": list(cls.bases),
        "decorators": list(cls.decorators),
        "lineno": cls.lineno,
        "end_lineno": cls.end_lineno,
        "doc_summary": cls.doc.summary,
        "doc_attributes": dict(cls.doc.attributes),
        "fields": [
            {
                "name": f.name,
                "annotation": f.annotation,
                "default": f.default,
                "doc": f.doc,
                "lineno": f.lineno,
            }
            for f in cls.fields
        ],
        "enum_members": [{"name": name, "value": value} for name, value in cls.enum_members],
        "compositions": [{"field": field, "target": target} for field, target in cls.compositions],
        "churn": churn,
        "methods": methods,
    }


def _build_edges(snap: RepoSnapshot) -> dict[str, list[dict[str, str]]]:
    """Compute sorted deduplicated architectural edges for a repository snapshot.

    Args:
        snap: Repository snapshot to derive dependency, relation, call, and raise edges from.

    Returns:
        Dictionary with `context_deps`, `module_deps`, `class_relations`,
        `call_edges`, and `raise_edges` lists.
    """

    # Index known classes and callables across the snapshot for cross-module resolution
    class_id_by_name: dict[str, str] = {}
    callable_id_by_name: dict[str, str] = {}
    for mod in sorted(snap.modules.values(), key=lambda m: m.module_name):
        for fn in mod.functions:
            callable_id_by_name.setdefault(fn.name, f"fn:{mod.module_name}.{fn.name}")
        for cls in mod.classes:
            class_id_by_name.setdefault(cls.name, f"cls:{mod.module_name}.{cls.name}")
            for method in cls.methods:
                qname = f"{cls.name}.{method.name}"
                callable_id_by_name.setdefault(qname, f"fn:{mod.module_name}.{qname}")

    # Collect unique edge tuples before converting to sorted dictionaries
    context_deps: set[tuple[str, str]] = set()
    module_deps: set[tuple[str, str]] = set()
    class_relations: set[tuple[str, str, str, str]] = set()
    call_edges: set[tuple[str, str]] = set()
    raise_edges: set[tuple[str, str, str]] = set()

    for mod in sorted(snap.modules.values(), key=lambda m: m.module_name):
        src_mod_id = f"mod:{mod.module_name}"
        src_ctx_id = f"ctx:{mod.context}"

        for imp in mod.internal_imports:
            target_mod = snap.modules.get(imp)
            if target_mod is None:
                continue
            if imp != mod.module_name:
                module_deps.add((src_mod_id, f"mod:{imp}"))
            if target_mod.context != mod.context:
                context_deps.add((src_ctx_id, f"ctx:{target_mod.context}"))

        for cls in mod.classes:
            src_cls_id = f"cls:{mod.module_name}.{cls.name}"
            for base in cls.bases:
                base_head = base.split("[", 1)[0].split(".")[-1]
                target_cls_id = class_id_by_name.get(base_head)
                if target_cls_id and target_cls_id != src_cls_id:
                    class_relations.add((src_cls_id, target_cls_id, "inheritance", "inherits"))
            for field_name, target_cls in cls.compositions:
                target_cls_id = class_id_by_name.get(target_cls)
                if target_cls_id and target_cls_id != src_cls_id:
                    class_relations.add((src_cls_id, target_cls_id, "composition", field_name))

        all_callables = list(mod.functions)
        for cls in mod.classes:
            all_callables.extend(cls.methods)

        for fn in all_callables:
            src_fn_id = f"fn:{mod.module_name}.{fn.qualified_name}"
            for call in fn.calls:
                target_fn_id = callable_id_by_name.get(call)
                if target_fn_id and target_fn_id != src_fn_id:
                    call_edges.add((src_fn_id, target_fn_id))
            for exc in fn.raises:
                exc_name = exc.split("(", 1)[0].strip()
                if exc_name:
                    raise_edges.add((src_fn_id, f"exc:{exc_name}", exc_name))

    return {
        "context_deps": [{"source": s, "target": t} for s, t in sorted(context_deps)],
        "module_deps": [{"source": s, "target": t} for s, t in sorted(module_deps)],
        "class_relations": [
            {"source": s, "target": t, "kind": k, "label": lbl}
            for s, t, k, lbl in sorted(class_relations)
        ],
        "call_edges": [
            {"source": s, "target": t, "kind": "calls", "label": "calls"}
            for s, t in sorted(call_edges)
        ],
        "raise_edges": [
            {"source": s, "target": t, "kind": "raises", "label": lbl}
            for s, t, lbl in sorted(raise_edges)
        ],
    }


def _update_lineage_history(
    lineage_records: dict[str, dict[str, Any]],
    index: int,
    commit: CommitInfo,
    deltas: list[SymbolDelta],
) -> None:
    """Append commit delta events into the structured lineage history map.

    Args:
        lineage_records: Mutable map keyed by `"<module>::<kind>::<symbol>"`.
        index: 0-based commit index in the exported timeline.
        commit: Commit metadata attributing the deltas.
        deltas: Structural symbol deltas introduced at `index`.
    """

    # Skip module scaffold deltas and record lifecycle transitions per symbol
    for delta in deltas:
        if delta.kind == "module":
            continue
        key = f"{delta.module}::{delta.kind}::{delta.symbol}"
        state = "removed" if delta.change == "removed" else "active"
        event = {
            "index": index,
            "sha": commit.short_sha,
            "ts": commit.file_ts,
            "change": delta.change,
            "subject": commit.subject,
        }
        existing = lineage_records.get(key)
        if existing is None:
            lineage_records[key] = {
                "module": delta.module,
                "kind": delta.kind,
                "symbol": delta.symbol,
                "state": state,
                "summary": delta.summary,
                "created_index": index,
                "created_ts": commit.file_ts,
                "created_sha": commit.short_sha,
                "last_index": index,
                "last_ts": commit.file_ts,
                "last_sha": commit.short_sha,
                "last_subject": commit.subject,
                "history": [event],
            }
        else:
            if delta.summary:
                existing["summary"] = delta.summary
            existing["state"] = state
            existing["last_index"] = index
            existing["last_ts"] = commit.file_ts
            existing["last_sha"] = commit.short_sha
            existing["last_subject"] = commit.subject
            existing["history"].append(event)


def _merge_external_lineage(
    lineage_records: dict[str, dict[str, Any]],
    lineage: dict[tuple[str, str, str], dict[str, str]],
) -> None:
    """Preserve any lineage entries passed in from upstream not yet in `lineage_records`.

    Args:
        lineage_records: Structured lineage map produced from commit deltas.
        lineage: Legacy upstream lineage dictionary keyed by `(module, kind, symbol)`.
    """

    # Add missing upstream lineage entries with stable schema defaults
    for (mod_name, kind, symbol), entry in lineage.items():
        key = f"{mod_name}::{kind}::{symbol}"
        if key in lineage_records:
            continue
        lineage_records[key] = {
            "module": mod_name,
            "kind": kind,
            "symbol": symbol,
            "state": entry.get("state", "active"),
            "summary": entry.get("summary", ""),
            "created_index": -1,
            "created_ts": entry.get("created_ts", ""),
            "created_sha": entry.get("created_sha", ""),
            "last_index": -1,
            "last_ts": entry.get("last_ts", ""),
            "last_sha": entry.get("last_sha", ""),
            "last_subject": entry.get("last_subject", ""),
            "history": [],
        }


def _update_cumulative_metrics(
    commit: CommitInfo,
    snap: RepoSnapshot,
    deltas: list[SymbolDelta],
    path_to_context: dict[str, str],
    mod_churn: dict[str, int],
    ctx_churn: dict[str, int],
    cls_churn: dict[tuple[str, str], int],
    mod_refs: dict[str, set[str]],
    ctx_refs: dict[str, set[str]],
) -> None:
    """Advance cumulative churn counters and ADR/SPEC reference sets for one commit.

    Args:
        commit: Commit metadata containing changed files and message refs.
        snap: Snapshot at this commit used to register current `repo_path -> context`.
        deltas: Symbol deltas used to attribute class-level churn.
        path_to_context: Cumulative mapping of file path to owning context.
        mod_churn: Mutable cumulative churn count per `repo_path`.
        ctx_churn: Mutable cumulative churn count per context name.
        cls_churn: Mutable cumulative churn count per `(module_name, class_name)`.
        mod_refs: Mutable cumulative ADR/SPEC ref set per `repo_path`.
        ctx_refs: Mutable cumulative ADR/SPEC ref set per context name.
    """

    # Register current snapshot file-to-context ownership so renamed/removed files map cleanly
    for mod in snap.modules.values():
        path_to_context[mod.repo_path] = mod.context

    # Increment module and context churn/refs once per commit touching each target
    touched_paths = {repo_path for _, repo_path in commit.changed_files}
    touched_contexts: set[str] = set()
    for repo_path in touched_paths:
        mod_churn[repo_path] = mod_churn.get(repo_path, 0) + 1
        if commit.refs:
            mod_refs.setdefault(repo_path, set()).update(commit.refs)
        ctx = path_to_context.get(repo_path)
        if ctx is not None:
            touched_contexts.add(ctx)

    for ctx in touched_contexts:
        ctx_churn[ctx] = ctx_churn.get(ctx, 0) + 1
        if commit.refs:
            ctx_refs.setdefault(ctx, set()).update(commit.refs)

    # Attribute class-level churn once per commit when a class or its members change
    touched_classes: set[tuple[str, str]] = set()
    for delta in deltas:
        if delta.kind == "class":
            touched_classes.add((delta.module, delta.symbol))
        elif delta.kind in {"method", "field"} and "." in delta.symbol:
            cls_name = delta.symbol.split(".", 1)[0]
            touched_classes.add((delta.module, cls_name))

    for key in touched_classes:
        cls_churn[key] = cls_churn.get(key, 0) + 1


def _build_commit_entry(
    index: int,
    commit: CommitInfo,
    snap: RepoSnapshot,
    deltas: list[SymbolDelta],
    mod_churn: dict[str, int],
    ctx_churn: dict[str, int],
    cls_churn: dict[tuple[str, str], int],
    mod_refs: dict[str, set[str]],
    ctx_refs: dict[str, set[str]],
    source_cache: dict[tuple[str, str], str | None],
) -> dict[str, Any]:
    """Serialize one commit entry with metrics, contexts, modules, snippets, and edges.

    Args:
        index: 0-based position in the exported commit timeline.
        commit: Commit metadata (real or synthetic `WORKTREE`).
        snap: Corresponding `RepoSnapshot`.
        deltas: Structural symbol deltas introduced at this commit.
        mod_churn: Cumulative churn count keyed by `repo_path`.
        ctx_churn: Cumulative churn count keyed by context name.
        cls_churn: Cumulative churn count keyed by `(module_name, class_name)`.
        mod_refs: Cumulative ADR/SPEC refs keyed by `repo_path`.
        ctx_refs: Cumulative ADR/SPEC refs keyed by context name.
        source_cache: Memoized file contents keyed by `(rev, repo_path)`.

    Returns:
        JSON-ready commit dictionary matching the Atlas `1.0` schema.
    """

    # Precompute test traceability mappings by production module and context
    tests_by_mod: dict[str, list[dict[str, Any]]] = {}
    test_files_by_ctx: dict[str, dict[str, int]] = {}
    for test_mod in snap.tests:
        seen_ctx_for_test: set[str] = set()
        for imp_mod in test_mod.imported_modules:
            tests_by_mod.setdefault(imp_mod, []).append(
                {"path": test_mod.repo_path, "count": test_mod.test_count}
            )
            prod_mod = snap.modules.get(imp_mod)
            if prod_mod is not None and prod_mod.context not in seen_ctx_for_test:
                seen_ctx_for_test.add(prod_mod.context)
                test_files_by_ctx.setdefault(prod_mod.context, {})[test_mod.repo_path] = (
                    test_mod.test_count
                )

    # Serialize modules sorted by dotted name while aggregating context metrics
    modules_payload: list[dict[str, Any]] = []
    ctx_acc: dict[str, dict[str, int]] = {}
    total_loc = 0
    total_classes = 0
    total_methods = 0
    total_functions = 0
    total_type_aliases = 0
    populated_modules = 0

    for mod in sorted(snap.modules.values(), key=lambda m: m.module_name):
        zone = _classify_zone(mod.context)
        all_fns = list(mod.functions)
        for cls in mod.classes:
            all_fns.extend(cls.methods)
        complexity_sum = sum(fn.complexity for fn in all_fns)
        complexity_max = max((fn.complexity for fn in all_fns), default=0)
        n_methods = sum(len(cls.methods) for cls in mod.classes)

        total_loc += mod.loc
        total_classes += len(mod.classes)
        total_methods += n_methods
        total_functions += len(mod.functions)
        total_type_aliases += len(mod.type_aliases)
        if mod.is_populated:
            populated_modules += 1

        acc = ctx_acc.setdefault(
            mod.context,
            {
                "files": 0,
                "populated_files": 0,
                "loc": 0,
                "classes": 0,
                "methods": 0,
                "functions": 0,
                "type_aliases": 0,
                "complexity_sum": 0,
            },
        )
        acc["files"] += 1
        acc["populated_files"] += 1 if mod.is_populated else 0
        acc["loc"] += mod.loc
        acc["classes"] += len(mod.classes)
        acc["methods"] += n_methods
        acc["functions"] += len(mod.functions)
        acc["type_aliases"] += len(mod.type_aliases)
        acc["complexity_sum"] += complexity_sum

        classes_payload = [
            _serialize_class(
                cls=cls,
                module_name=mod.module_name,
                rev=snap.rev,
                repo_path=mod.repo_path,
                churn=cls_churn.get((mod.module_name, cls.name), 0),
                source_cache=source_cache,
            )
            for cls in mod.classes
        ]
        functions_payload = [
            _serialize_callable(
                fn=fn,
                module_name=mod.module_name,
                rev=snap.rev,
                repo_path=mod.repo_path,
                source_cache=source_cache,
            )
            for fn in mod.functions
        ]
        mapped_tests = sorted(
            tests_by_mod.get(mod.module_name, []),
            key=lambda item: str(item["path"]),
        )

        modules_payload.append(
            {
                "id": f"mod:{mod.module_name}",
                "module_name": mod.module_name,
                "short_name": mod.module_name.removeprefix(f"{_ROOT_PKG}."),
                "repo_path": mod.repo_path,
                "context": mod.context,
                "layer": mod.layer,
                "zone": zone,
                "is_populated": mod.is_populated,
                "loc": mod.loc,
                "doc": mod.doc,
                "exports": list(mod.exports),
                "internal_imports": list(mod.internal_imports),
                "external_imports": list(mod.external_imports),
                "constants": [
                    {
                        "name": c.name,
                        "annotation": c.annotation,
                        "value": c.value_preview,
                        "lineno": c.lineno,
                    }
                    for c in mod.constants
                ],
                "type_aliases": [
                    {"name": t.name, "value": t.value, "lineno": t.lineno} for t in mod.type_aliases
                ],
                "churn": mod_churn.get(mod.repo_path, 0),
                "complexity_max": complexity_max,
                "complexity_sum": complexity_sum,
                "docstring_coverage": _compute_docstring_coverage(mod),
                "mapped_tests": mapped_tests,
                "refs": sorted(mod_refs.get(mod.repo_path, set())),
                "classes": classes_payload,
                "functions": functions_payload,
            }
        )

    # Assemble sorted context summaries combining snapshot metrics and cumulative history
    contexts_payload = [
        {
            "id": f"ctx:{ctx_name}",
            "name": ctx_name,
            "zone": _classify_zone(ctx_name),
            "files": acc["files"],
            "populated_files": acc["populated_files"],
            "loc": acc["loc"],
            "classes": acc["classes"],
            "methods": acc["methods"],
            "functions": acc["functions"],
            "type_aliases": acc["type_aliases"],
            "complexity_sum": acc["complexity_sum"],
            "churn": ctx_churn.get(ctx_name, 0),
            "test_count": sum(test_files_by_ctx.get(ctx_name, {}).values()),
            "refs": sorted(ctx_refs.get(ctx_name, set())),
        }
        for ctx_name, acc in sorted(ctx_acc.items())
    ]

    # Tally delta counts and serialize commit header and architectural edges
    added = sum(1 for d in deltas if d.change == "added")
    modified = sum(1 for d in deltas if d.change == "modified")
    removed = sum(1 for d in deltas if d.change == "removed")
    total_symbols = total_classes + total_methods + total_functions + total_type_aliases

    return {
        "index": index,
        "sha": commit.sha,
        "short_sha": commit.short_sha,
        "parent": commit.parent,
        "iso_date": commit.iso_date,
        "file_ts": commit.file_ts,
        "author": commit.author,
        "subject": commit.subject,
        "body": commit.body,
        "category": _classify_commit_category(commit.sha, commit.subject),
        "refs": list(commit.refs),
        "changed_files": [
            {"status": status, "path": path} for status, path in commit.changed_files
        ],
        "metrics": {
            "total_modules": len(snap.modules),
            "populated_modules": populated_modules,
            "total_loc": total_loc,
            "total_classes": total_classes,
            "total_methods": total_methods,
            "total_functions": total_functions,
            "total_type_aliases": total_type_aliases,
            "total_symbols": total_symbols,
            "total_tests": sum(t.test_count for t in snap.tests),
            "added": added,
            "modified": modified,
            "removed": removed,
        },
        "deltas": [
            {
                "change": d.change,
                "module": d.module,
                "kind": d.kind,
                "symbol": d.symbol,
                "summary": d.summary,
                "detail": d.detail,
            }
            for d in deltas
        ],
        "adrs": sorted(snap.adr_files),
        "specs": sorted(snap.spec_files),
        "contexts": contexts_payload,
        "modules": modules_payload,
        "edges": _build_edges(snap),
    }


def build_atlas_payload(
    commits: list[CommitInfo],
    snapshots: list[RepoSnapshot],
    deltas_list: list[list[SymbolDelta]],
    lineage: dict[tuple[str, str, str], dict[str, str]],
    *,
    repo_root: Path,
    repo_name: str = "Summa Chrestorum X (SCX)",
    worktree_snapshot: RepoSnapshot | None = None,
    worktree_deltas: list[SymbolDelta] | None = None,
) -> dict[str, Any]:
    """Build the complete `schema_version: "1.0"` temporal Code Atlas JSON payload.

    Args:
        commits: Chronologically ordered commit metadata list.
        snapshots: Repository snapshots aligned 1:1 with `commits`.
        deltas_list: Symbol delta lists aligned 1:1 with `commits`.
        lineage: Upstream lineage mapping keyed by `(module, kind, symbol)`.
        repo_root: Filesystem path to the target repository root.
        repo_name: Display name for the exported repository.
        worktree_snapshot: Optional live working-tree snapshot appended as `"WORKTREE"`.
        worktree_deltas: Optional deltas corresponding to `worktree_snapshot`.

    Returns:
        JSON-serializable dictionary conforming to the SCX Code Atlas `1.0` schema.

    Raises:
        ValueError: If `commits`, `snapshots`, and `deltas_list` differ in length.
    """

    # Enforce strict positional alignment across commit metadata, snapshots, and deltas
    if not (len(commits) == len(snapshots) == len(deltas_list)):
        raise ValueError(
            "commits, snapshots, and deltas_list must have equal length; got "
            f"{len(commits)}, {len(snapshots)}, {len(deltas_list)}"
        )

    # Assemble timeline sequence, optionally appending the synthetic WORKTREE entry
    timeline: list[tuple[CommitInfo, RepoSnapshot, list[SymbolDelta]]] = list(
        zip(commits, snapshots, deltas_list, strict=True)
    )
    if worktree_snapshot is not None:
        wt_commit = CommitInfo(
            sha="WORKTREE",
            short_sha="WORKTREE",
            parent=commits[-1].sha if commits else None,
            iso_date="Uncommitted working tree",
            file_ts="WORKTREE",
            author="local",
            subject="Working tree (uncommitted changes)",
            body="",
            refs=(),
            changed_files=(),
        )
        timeline.append((wt_commit, worktree_snapshot, worktree_deltas or []))

    # Walk timeline chronologically accumulating churn, refs, lineage history, and snippets
    path_to_context: dict[str, str] = {}
    mod_churn: dict[str, int] = {}
    ctx_churn: dict[str, int] = {}
    cls_churn: dict[tuple[str, str], int] = {}
    mod_refs: dict[str, set[str]] = {}
    ctx_refs: dict[str, set[str]] = {}
    source_cache: dict[tuple[str, str], str | None] = {}
    lineage_records: dict[str, dict[str, Any]] = {}
    commits_payload: list[dict[str, Any]] = []

    for index, (commit, snap, deltas) in enumerate(timeline):
        _update_cumulative_metrics(
            commit=commit,
            snap=snap,
            deltas=deltas,
            path_to_context=path_to_context,
            mod_churn=mod_churn,
            ctx_churn=ctx_churn,
            cls_churn=cls_churn,
            mod_refs=mod_refs,
            ctx_refs=ctx_refs,
        )
        _update_lineage_history(lineage_records, index, commit, deltas)
        commits_payload.append(
            _build_commit_entry(
                index=index,
                commit=commit,
                snap=snap,
                deltas=deltas,
                mod_churn=mod_churn,
                ctx_churn=ctx_churn,
                cls_churn=cls_churn,
                mod_refs=mod_refs,
                ctx_refs=ctx_refs,
                source_cache=source_cache,
            )
        )

    # Preserve any extra upstream lineage records not present in commit deltas
    _merge_external_lineage(lineage_records, lineage)

    return {
        "schema_version": SCHEMA_VERSION,
        "repo_name": repo_name,
        "repo_root": repo_root.resolve().as_posix(),
        "generated_at": datetime.now(UTC).isoformat(),
        "head_sha": commits[-1].short_sha if commits else "WORKTREE",
        "commits": commits_payload,
        "lineage": dict(sorted(lineage_records.items())),
    }


def write_atlas_json(payload: dict[str, Any], out_path: Path) -> Path:
    """Write an Atlas payload dictionary as UTF-8 formatted JSON with trailing newline.

    Creates parent directories if they do not yet exist.

    Args:
        payload: JSON-serializable payload produced by `build_atlas_payload`.
        out_path: Destination file path for the JSON artifact.

    Returns:
        The written `out_path`.
    """

    # Ensure destination directory exists before writing UTF-8 formatted JSON
    out_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    out_path.write_text(serialized, encoding="utf-8")
    return out_path
