"""Orchestration pipeline for Code Atlas sync, rebuild, diff, watch, and Git hooks.

Coordinates AST snapshot extraction, symbol diffing, lineage tracking, Mermaid
diagram generation, Markdown dossier emission, and cache-aware headless Chrome
batch rendering. Depends on sibling `code_atlas` modules (`ast_extractor`,
`diff_engine`, `git_inspector`, `image_renderer`, `markdown_writers`,
`mermaid_builders`, `models`). Exposes `run_sync`, `run_diff_bundle`,
`run_watch`, and `install_post_commit_hook`, with no import side effects.
"""

from __future__ import annotations

import json
import shutil
import stat
import time
from pathlib import Path

from .ast_extractor import build_repo_snapshot
from .atlas_exporter import build_atlas_payload, write_atlas_json
from .diff_engine import diff_snapshots, update_lineage
from .git_inspector import get_head_info, list_commits
from .html_builder import build_atlas_html
from .image_renderer import render_jobs
from .markdown_writers import (
    write_commit_dossier,
    write_history_index,
    write_latest_atlas,
    write_master_readme,
    write_strategic_overview,
)
from .mermaid_builders import (
    build_behavior_call_graph,
    build_class_diagram,
    build_commit_diff_diagram,
    build_dependency_graph,
    build_evolution_timeline,
    build_growth_chart,
    build_strategic_contexts_diagram,
)
from .models import CommitInfo, RenderJob, RepoSnapshot, SymbolDelta

_STATE_FILE = ".atlas_state.json"


def _load_state(out_dir: Path) -> dict[str, str]:
    """Load persisted diagram content-hash cache from out_dir."""

    # Return empty cache when no previous state file exists
    state_path = out_dir / _STATE_FILE
    if not state_path.exists():
        return {}

    # Extract string-keyed content-hash map from persisted JSON payload
    raw = json.loads(state_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        hashes = raw.get("hashes", {})
        if isinstance(hashes, dict):
            return {str(k): str(v) for k, v in hashes.items()}
    return {}


def _save_state(out_dir: Path, hashes: dict[str, str], head_sha: str) -> None:
    """Persist diagram content-hash cache to out_dir."""

    # Ensure output directory exists and persist sorted cache payload with HEAD SHA
    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = out_dir / _STATE_FILE
    payload = {"head": head_sha, "hashes": dict(sorted(hashes.items()))}
    state_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _queue_diagram(
    jobs: list[RenderJob],
    diagram_id: str,
    code: str | None,
    images_dir: Path,
    stem: str,
    formats: set[str],
    emit_images: bool,
    title: str = "",
    subtitle: str = "",
) -> tuple[str | None, str | None]:
    """Append a `RenderJob` when enabled and return relative Markdown image links.

    Args:
        jobs: Mutable job list to append the queued `RenderJob` into.
        diagram_id: Unique job identifier passed to the CDP renderer.
        code: Mermaid diagram markup, or None to skip queueing.
        images_dir: Target directory for rendered image files.
        stem: Base filename without extension.
        formats: Enabled image formats subset of `{jpg, svg, png}`.
        emit_images: False to disable rendering while retaining Mermaid Markdown.

    Returns:
        Tuple `(rel_jpg, rel_svg)` for Markdown embeds, or `(None, None)` if skipped.
    """

    # Skip queueing when diagram markup is empty or image emission is disabled
    if code is None or not emit_images:
        return None, None

    # Register render job for requested formats and return relative Markdown links
    svg_path = images_dir / f"{stem}.svg" if "svg" in formats else None
    jpg_path = images_dir / f"{stem}.jpg" if "jpg" in formats else None
    png_path = images_dir / f"{stem}.png" if "png" in formats else None
    jobs.append(
        RenderJob(
            diagram_id=diagram_id,
            code=code,
            svg_path=svg_path,
            jpg_path=jpg_path,
            png_path=png_path,
            title=title,
            subtitle=subtitle,
        )
    )
    rel_jpg = f"images/{stem}.jpg" if jpg_path else None
    rel_svg = f"images/{stem}.svg" if svg_path else None
    return rel_jpg, rel_svg


def _count_snapshot_symbols(snap: RepoSnapshot) -> int:
    """Count total classes, methods, top-level functions, and type aliases in a snapshot."""
    total = 0
    for mod in snap.modules.values():
        total += len(mod.classes)
        total += sum(len(c.methods) for c in mod.classes)
        total += len(mod.functions)
        total += len(mod.type_aliases)
    return total


def run_sync(
    *,
    src_root: Path,
    tests_root: Path,
    out_dir: Path,
    root_pkg: str = "scx",
    base: str | None = None,
    target: str = "HEAD",
    formats: set[str] | None = None,
    emit_images: bool = True,
    include_worktree: bool = True,
    force_rebuild: bool = False,
) -> dict[str, int]:
    """Generate strategic overview, latest 4-zoom atlas, and dated commit history.

    Persists diagram content-hash cache in `out_dir/.atlas_state.json` so
    unchanged Mermaid outputs are skipped on incremental runs. When
    `force_rebuild` is True, deletes and recreates `out_dir` first.

    Args:
        src_root: Repo-relative source root path.
        tests_root: Repo-relative test suite root path.
        out_dir: Destination root directory for generated Markdown and images.
        root_pkg: Root Python package name.
        base: Optional exclusive lower-bound Git ref; None walks from repo root.
        target: Inclusive upper-bound Git ref (default `"HEAD"`).
        formats: Requested image formats; defaults to `{"jpg", "svg"}`.
        emit_images: Whether to render Mermaid diagrams to image files.
        include_worktree: Whether to append a synthetic `WORKTREE` entry when dirty.
        force_rebuild: Whether to wipe `out_dir` and ignore cached hashes.

    Returns:
        Summary dictionary with keys `commits`, `symbols`, `rendered`, `cached`,
        `atlas_json`, and `atlas_html`.

    Raises:
        RuntimeError: If headless Chrome image rendering fails.
        subprocess.CalledProcessError: If Git history inspection fails.
    """

    # Reset output directory on forced rebuild and initialize hash cache
    active_formats = formats if formats is not None else {"jpg", "svg"}
    if force_rebuild and out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    cache = {} if force_rebuild else _load_state(out_dir)
    commits = list_commits(base, target)
    jobs: list[RenderJob] = []
    history_entries: list[dict[str, object]] = []
    snapshots: list[RepoSnapshot] = []
    deltas_list: list[list[SymbolDelta]] = []
    lineage: dict[tuple[str, str, str], dict[str, str]] = {}

    history_dir = out_dir / "history"
    old_snap: RepoSnapshot | None = (
        build_repo_snapshot(base, src_root, tests_root, root_pkg) if base else None
    )
    latest_snap: RepoSnapshot | None = old_snap

    # Walk commits chronologically, building per-commit deltas, diagrams, and dossiers
    for commit in commits:
        new_snap = build_repo_snapshot(commit.sha, src_root, tests_root, root_pkg)
        deltas = diff_snapshots(old_snap, new_snap)
        update_lineage(lineage, commit, deltas)
        snapshots.append(new_snap)
        deltas_list.append(deltas)

        touched_modules = {
            mod_name
            for mod_name, mod in new_snap.modules.items()
            if mod.is_populated and any(rp == mod.repo_path for _, rp in commit.changed_files)
        }
        touched_modules |= {
            d.module
            for d in deltas
            if d.module in new_snap.modules and new_snap.modules[d.module].is_populated
        }

        diff_code = build_commit_diff_diagram(commit, deltas, old_snap, new_snap)
        cls_code = (
            build_class_diagram(new_snap, only_modules=touched_modules) if touched_modules else None
        )
        beh_code = (
            build_behavior_call_graph(new_snap, only_modules=touched_modules)
            if touched_modules
            else None
        )

        folder_name = f"{commit.file_ts} {commit.short_sha}"
        commit_dir = history_dir / folder_name
        commit_images = commit_dir / "images"

        commit_sub = f"{commit.file_ts} • {commit.short_sha} • {commit.subject[:72]}"
        img_rels = {
            "diff": _queue_diagram(
                jobs,
                f"c_{commit.short_sha}_diff",
                diff_code,
                commit_images,
                "diff",
                active_formats,
                emit_images,
                title=f"Commit Diff Map — {commit.short_sha}",
                subtitle=commit_sub,
            ),
            "classes": _queue_diagram(
                jobs,
                f"c_{commit.short_sha}_classes",
                cls_code,
                commit_images,
                "classes",
                active_formats,
                emit_images,
                title=f"Affected Class Contracts — {commit.short_sha}",
                subtitle=commit_sub,
            ),
            "behavior": _queue_diagram(
                jobs,
                f"c_{commit.short_sha}_behavior",
                beh_code,
                commit_images,
                "behavior",
                active_formats,
                emit_images,
                title=f"Behavioral Call & Exception Graph — {commit.short_sha}",
                subtitle=commit_sub,
            ),
        }

        write_commit_dossier(
            commit_dir / f"{folder_name}.md",
            commit,
            deltas,
            new_snap,
            diff_code,
            cls_code,
            beh_code,
            img_rels,
        )

        n_add = sum(1 for d in deltas if d.change == "added")
        n_mod = sum(1 for d in deltas if d.change == "modified")
        n_rem = sum(1 for d in deltas if d.change == "removed")
        history_entries.append(
            {
                "short_sha": commit.short_sha,
                "file_ts": commit.file_ts,
                "folder_name": folder_name,
                "subject": commit.subject,
                "refs_str": ", ".join(f"`{r}`" for r in commit.refs) or "none",
                "added": n_add,
                "modified": n_mod,
                "removed": n_rem,
                "total_symbols": _count_snapshot_symbols(new_snap),
                "total_tests": sum(t.test_count for t in new_snap.tests),
            }
        )
        old_snap = new_snap
        latest_snap = new_snap

    # Fall back to target snapshot when commit range yielded no commits
    if latest_snap is None:
        latest_snap = build_repo_snapshot(target, src_root, tests_root, root_pkg)

    head_label = commits[-1].short_sha if commits else target

    # Shared timeline & growth diagrams
    timeline_code = build_evolution_timeline(history_entries)
    growth_code = build_growth_chart(history_entries)
    hist_images = history_dir / "images"
    range_label = f"{base}..{target}" if base else f"root..{target}"
    hist_img_rels = {
        "timeline": _queue_diagram(
            jobs,
            "hist_timeline",
            timeline_code,
            hist_images,
            "timeline",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Evolution Timeline",
            subtitle=f"Chronological Commit Lineage • {range_label} • {len(commits)} Commits",
        ),
        "growth": _queue_diagram(
            jobs,
            "hist_growth",
            growth_code,
            hist_images,
            "growth",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Codebase Growth",
            subtitle=f"Symbols vs Test Functions Across {len(commits)} Commits",
        ),
    }
    write_history_index(
        history_dir / "INDEX.md",
        range_label,
        history_entries,
        lineage,
        timeline_code,
        growth_code,
        hist_img_rels,
    )

    # Latest 4-Zoom Code Atlas
    strategic_code = build_strategic_contexts_diagram(latest_snap)
    deps_code = build_dependency_graph(latest_snap, include_empty=False)
    classes_code = build_class_diagram(latest_snap)
    behavior_code = build_behavior_call_graph(latest_snap)
    latest_images = out_dir / "latest" / "images"
    latest_img_rels = {
        "strategic": _queue_diagram(
            jobs,
            "latest_strategic",
            strategic_code,
            latest_images,
            "01_strategic_contexts",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Strategic Context Map",
            subtitle=f"Hub-and-Spoke Modular Monolith • Snapshot {head_label}",
        ),
        "deps": _queue_diagram(
            jobs,
            "latest_deps",
            deps_code,
            latest_images,
            "02_dependencies",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Module Dependency Graph",
            subtitle=f"Zoom 1 Internal Import Topology • Snapshot {head_label}",
        ),
        "classes": _queue_diagram(
            jobs,
            "latest_classes",
            classes_code,
            latest_images,
            "03_classes",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Class & Contract Architecture",
            subtitle=f"Zoom 2 Value Objects, Enums, Fields & Compositions • Snapshot {head_label}",
        ),
        "behavior": _queue_diagram(
            jobs,
            "latest_behavior",
            behavior_code,
            latest_images,
            "04_behavior_calls",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Behavioral Call & Exception Graph",
            subtitle=f"Zoom 3 Internal Calls, Complexity & Invariants • Snapshot {head_label}",
        ),
    }
    write_latest_atlas(
        out_dir / "latest" / "CODE_ATLAS.md",
        latest_snap,
        head_label,
        strategic_code,
        deps_code,
        classes_code,
        behavior_code,
        latest_img_rels,
    )

    # Strategic Overview
    strat_images = out_dir / "strategic" / "images"
    strat_img_rels = {
        "strategic": _queue_diagram(
            jobs,
            "strat_contexts",
            strategic_code,
            strat_images,
            "01_strategic_contexts",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Strategic Context Map",
            subtitle=f"Hub-and-Spoke Modular Monolith • Snapshot {head_label}",
        ),
        "timeline": _queue_diagram(
            jobs,
            "strat_timeline",
            timeline_code,
            strat_images,
            "02_evolution_timeline",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Evolution Timeline",
            subtitle=f"Chronological Commit Lineage • {range_label} • {len(commits)} Commits",
        ),
        "growth": _queue_diagram(
            jobs,
            "strat_growth",
            growth_code,
            strat_images,
            "03_codebase_growth",
            active_formats,
            emit_images,
            title="Summa Chrestorum X (SCX) — Codebase Growth",
            subtitle=f"Symbols vs Test Functions Across {len(commits)} Commits",
        ),
    }
    write_strategic_overview(
        out_dir / "strategic" / "STRATEGIC_OVERVIEW.md",
        latest_snap,
        head_label,
        history_entries,
        strategic_code,
        timeline_code,
        growth_code,
        strat_img_rels,
    )

    write_master_readme(
        out_dir / "README.md",
        head_label,
        len(commits),
        len(lineage),
        sum(t.test_count for t in latest_snap.tests),
    )

    # Optionally capture uncommitted working tree changes as a synthetic WORKTREE snapshot
    worktree_snapshot: RepoSnapshot | None = None
    worktree_deltas: list[SymbolDelta] | None = None
    if include_worktree and get_head_info()[1]:
        worktree_snapshot = build_repo_snapshot("WORKTREE", src_root, tests_root, root_pkg)
        worktree_deltas = diff_snapshots(latest_snap, worktree_snapshot)

    # Export canonical temporal AST JSON and self-contained interactive HTML cockpit
    payload = build_atlas_payload(
        commits,
        snapshots,
        deltas_list,
        lineage,
        repo_root=Path.cwd(),
        worktree_snapshot=worktree_snapshot,
        worktree_deltas=worktree_deltas,
    )
    write_atlas_json(payload, out_dir / "atlas_data.json")
    build_atlas_html(payload, out_dir / "atlas.html")

    # Render queued Mermaid jobs via cache-aware batch renderer and save state
    rendered = 0
    cached = 0
    if emit_images and jobs:
        rendered, cached = render_jobs(jobs, cache, out_dir)

    _save_state(out_dir, cache, head_label)
    return {
        "commits": len(commits),
        "symbols": len(lineage),
        "rendered": rendered,
        "cached": cached,
        "atlas_json": 1,
        "atlas_html": 1,
    }


def run_diff_bundle(
    *,
    src_root: Path,
    tests_root: Path,
    out_dir: Path,
    base: str,
    target: str = "HEAD",
    root_pkg: str = "scx",
    formats: set[str] | None = None,
    emit_images: bool = True,
) -> dict[str, int]:
    """Generate an ad-hoc visual diff dossier under `out_dir/diff/` between two refs.

    Args:
        src_root: Repo-relative source root path.
        tests_root: Repo-relative test suite root path.
        out_dir: Root Code Atlas output directory.
        base: Baseline Git revision.
        target: Target Git revision or `"WORKTREE"` (default `"HEAD"`).
        root_pkg: Root Python package name.
        formats: Requested image formats; defaults to `{"jpg", "svg"}`.
        emit_images: Whether to render Mermaid diagrams to image files.

    Returns:
        Summary dictionary with keys `deltas`, `rendered`, and `cached`.

    Raises:
        RuntimeError: If headless Chrome image rendering fails.
    """

    # Build base/target snapshots and compute structural symbol deltas
    active_formats = formats if formats is not None else {"jpg", "svg"}
    cache = _load_state(out_dir)
    old_snap = build_repo_snapshot(base, src_root, tests_root, root_pkg)
    new_snap = build_repo_snapshot(target, src_root, tests_root, root_pkg)
    deltas = diff_snapshots(old_snap, new_snap)
    touched = {
        d.module
        for d in deltas
        if d.module in new_snap.modules and new_snap.modules[d.module].is_populated
    }

    # Wrap diff range in a synthetic CommitInfo so dossier writer can reuse commit layout
    synth_commit = CommitInfo(
        sha=target,
        short_sha=target[:7] if len(target) >= 7 else target,
        parent=base,
        iso_date=f"{base}..{target}",
        file_ts="diff",
        author="local",
        subject=f"Diff {base}..{target}",
        body="",
        refs=(),
        changed_files=tuple(("M", new_snap.modules[m].repo_path) for m in sorted(touched)),
    )
    diff_code = build_commit_diff_diagram(synth_commit, deltas, old_snap, new_snap)
    cls_code = build_class_diagram(new_snap, only_modules=touched) if touched else None
    beh_code = build_behavior_call_graph(new_snap, only_modules=touched) if touched else None

    diff_dir = out_dir / "diff"
    diff_images = diff_dir / "images"
    jobs: list[RenderJob] = []
    img_rels = {
        "diff": _queue_diagram(
            jobs, "adhoc_diff", diff_code, diff_images, "diff", active_formats, emit_images
        ),
        "classes": _queue_diagram(
            jobs, "adhoc_classes", cls_code, diff_images, "classes", active_formats, emit_images
        ),
        "behavior": _queue_diagram(
            jobs, "adhoc_behavior", beh_code, diff_images, "behavior", active_formats, emit_images
        ),
    }
    write_commit_dossier(
        diff_dir / "DIFF_REPORT.md",
        synth_commit,
        deltas,
        new_snap,
        diff_code,
        cls_code,
        beh_code,
        img_rels,
    )

    # Export interactive two-snapshot cockpit bundle under out_dir/diff
    base_commit = CommitInfo(
        sha=base,
        short_sha=base[:7] if len(base) >= 7 else base,
        parent=None,
        iso_date=f"base ({base})",
        file_ts="base",
        author="local",
        subject=f"Base {base}",
        body="",
        refs=(),
        changed_files=(),
    )
    diff_lineage: dict[tuple[str, str, str], dict[str, str]] = {}
    update_lineage(diff_lineage, synth_commit, deltas)
    diff_payload = build_atlas_payload(
        [base_commit, synth_commit],
        [old_snap, new_snap],
        [[], deltas],
        diff_lineage,
        repo_root=Path.cwd(),
    )
    write_atlas_json(diff_payload, diff_dir / "atlas_data.json")
    build_atlas_html(diff_payload, diff_dir / "atlas.html")

    # Render ad-hoc diff images (if enabled) and persist updated cache state
    rendered = 0
    cached = 0
    if emit_images and jobs:
        rendered, cached = render_jobs(jobs, cache, out_dir)
    _save_state(out_dir, cache, cache.get("head", target))
    return {
        "deltas": len(deltas),
        "rendered": rendered,
        "cached": cached,
        "atlas_json": 1,
        "atlas_html": 1,
    }


def run_watch(
    *,
    src_root: Path,
    tests_root: Path,
    out_dir: Path,
    interval_seconds: int = 300,
    root_pkg: str = "scx",
    formats: set[str] | None = None,
    emit_images: bool = True,
    include_worktree: bool = True,
) -> None:
    """Poll Git `HEAD` continuously and trigger incremental sync when SHA advances.

    Runs indefinitely until interrupted (e.g. `KeyboardInterrupt`).

    Args:
        src_root: Repo-relative source root path.
        tests_root: Repo-relative test suite root path.
        out_dir: Destination root directory for generated Markdown and images.
        interval_seconds: Sleep duration between `HEAD` polls in seconds.
        root_pkg: Root Python package name.
        formats: Optional image format set forwarded to `run_sync`.
        emit_images: Whether to render Mermaid diagrams to image files.
        include_worktree: Whether to include uncommitted changes when dirty.
    """

    # Poll HEAD continuously and trigger incremental sync whenever SHA advances
    last_head = ""
    print(f"Watching git HEAD every {interval_seconds}s (Ctrl+C to stop)...")
    while True:
        head_sha, is_dirty = get_head_info()
        if head_sha != last_head:
            stats = run_sync(
                src_root=src_root,
                tests_root=tests_root,
                out_dir=out_dir,
                root_pkg=root_pkg,
                formats=formats,
                emit_images=emit_images,
                include_worktree=include_worktree,
                force_rebuild=False,
            )
            print(
                f"[sync {head_sha} dirty={is_dirty}] commits={stats['commits']} "
                f"rendered={stats['rendered']} cached={stats['cached']}"
            )
            last_head = head_sha
        time.sleep(interval_seconds)


def install_post_commit_hook(repo_root: Path) -> Path:
    """Install an idempotent non-blocking Git `post-commit` hook running Code Atlas sync.

    Appends the marker-guarded hook snippet once without overwriting existing hook
    commands and ensures executable permission bits are set.

    Args:
        repo_root: Root directory of the target Git repository containing `.git/`.

    Returns:
        Path to the installed `.git/hooks/post-commit` script.
    """

    # Append idempotent hook snippet once and ensure script remains executable
    hooks_dir = repo_root / ".git" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_path = hooks_dir / "post-commit"
    marker = "# SCX_CODE_ATLAS_HOOK"
    snippet = (
        f"\n{marker}\nuv run --no-sync python scripts/run_code_atlas.py sync >/dev/null 2>&1 &\n"
    )
    if hook_path.exists():
        content = hook_path.read_text(encoding="utf-8")
        if marker in content:
            return hook_path
        hook_path.write_text(content.rstrip() + "\n" + snippet, encoding="utf-8")
    else:
        hook_path.write_text("#!/usr/bin/env bash\n" + snippet, encoding="utf-8")
    current_mode = hook_path.stat().st_mode
    hook_path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return hook_path
