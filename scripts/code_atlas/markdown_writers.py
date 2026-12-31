"""Markdown writers for strategic overview, latest 4-zoom atlas, history dossiers, and hub.

Formats repository snapshots, structural deltas, symbol lineage tables, and
rendered image/Mermaid embeds into linked Markdown documentation under
`docs/diagrams/`. Depends on `pathlib`, `urllib.parse`, and `.models`. Exposes
`render_zoom4_atlas`, `write_commit_dossier`, `write_history_index`,
`write_latest_atlas`, `write_strategic_overview`, and `write_master_readme`,
with no import side effects.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from .models import CommitInfo, ModuleSnapshot, RepoSnapshot, SymbolDelta


def _url(rel_path: str) -> str:
    """URL-encode spaces and special characters while keeping path separators."""
    return quote(rel_path, safe="/#")


def _diagram_section(
    title: str,
    mermaid_code: str | None,
    img_jpg_rel: str | None,
    img_svg_rel: str | None,
    description: str = "",
) -> list[str]:
    """Format a Markdown section embedding JPG + SVG link + collapsible Mermaid source."""

    # Skip section entirely when diagram generation produced no output
    if mermaid_code is None:
        return []

    # Emit heading, optional image embeds, and collapsible Mermaid source block
    lines = [f"## {title}", ""]
    if description:
        lines.extend([description, ""])
    if img_jpg_rel:
        lines.append(f"![{title}]({_url(img_jpg_rel)})")
        lines.append("")
    if img_svg_rel:
        lines.append(f"Vector image: [{Path(img_svg_rel).name}]({_url(img_svg_rel)})")
        lines.append("")
    if img_jpg_rel or img_svg_rel:
        lines.extend(
            [
                "<details>",
                "<summary>Mermaid source</summary>",
                "",
                "```mermaid",
                mermaid_code,
                "```",
                "",
                "</details>",
                "",
            ]
        )
    else:
        lines.extend(["```mermaid", mermaid_code, "```", ""])
    return lines


def _map_tests_to_modules(snap: RepoSnapshot) -> dict[str, list[tuple[str, int]]]:
    """Return mapping of production module_name -> list of (test_repo_path, test_count)."""

    # Invert test-module import lists into production-module -> tests lookup
    mapping: dict[str, list[tuple[str, int]]] = {}
    for test_mod in snap.tests:
        for imp in test_mod.imported_modules:
            mapping.setdefault(imp, []).append((test_mod.repo_path, test_mod.test_count))
    return mapping


def render_zoom4_atlas(
    snap: RepoSnapshot,
    rel_prefix_to_repo_root: str,
    only_modules: set[str] | None = None,
) -> str:
    """Render a clickable Zoom-4 deep symbol atlas with line-anchored source links.

    Args:
        snap: Repository snapshot providing populated modules and test mappings.
        rel_prefix_to_repo_root: Relative directory prefix (e.g. `"../../../"`)
            resolving links from the target Markdown file back to repository root.
        only_modules: Optional whitelist of dotted module names to include.

    Returns:
        Rendered Markdown text, or an italic empty-scope notice if none match.
    """

    # Filter populated modules in scope and map associated test files
    test_map = _map_tests_to_modules(snap)
    target_mods = [
        mod
        for name, mod in sorted(snap.modules.items())
        if mod.is_populated and (only_modules is None or name in only_modules)
    ]
    if not target_mods:
        return "_No populated Python modules in scope._\n"

    # Render module header, metadata bar, imports, tests, constants, and type aliases
    lines: list[str] = []
    for mod in target_mods:
        file_link = _url(f"{rel_prefix_to_repo_root}{mod.repo_path}")
        lines.append(f"### [{mod.repo_path}]({file_link})")
        lines.append("")
        meta = [
            f"Context: `{mod.context}`",
            f"Layer: `{mod.layer}`",
            f"LOC: `{mod.loc}`",
        ]
        if mod.exports:
            meta.append(f"`__all__`: {', '.join(f'`{e}`' for e in mod.exports)}")
        lines.append(" | ".join(meta))
        lines.append("")
        if mod.doc:
            lines.append(f"> {mod.doc}")
            lines.append("")
        if mod.internal_imports:
            lines.append(
                f"* **Internal imports:** {', '.join(f'`{i}`' for i in mod.internal_imports)}"
            )
        if mod.external_imports:
            lines.append(
                f"* **External imports:** {', '.join(f'`{i}`' for i in mod.external_imports)}"
            )
        related_tests = test_map.get(mod.module_name, [])
        if related_tests:
            t_links = [
                f"[{Path(tp).name}]({_url(f'{rel_prefix_to_repo_root}{tp}')}) (`{tc}` tests)"
                for tp, tc in related_tests
            ]
            lines.append(f"* **Mapped tests:** {', '.join(t_links)}")
        if mod.constants:
            c_items = [
                f"[`{c.name}`]({_url(f'{rel_prefix_to_repo_root}{mod.repo_path}#L{c.lineno}')})"
                for c in mod.constants
            ]
            lines.append(f"* **Constants:** {', '.join(c_items)}")
        if mod.type_aliases:
            for ta in mod.type_aliases:
                ta_link = _url(f"{rel_prefix_to_repo_root}{mod.repo_path}#L{ta.lineno}")
                lines.append(f"* **Type alias:** [`type {ta.name} = {ta.value}`]({ta_link})")
        lines.append("")

        # Render expandable class card with enum members, fields, compositions, and methods
        for cls in mod.classes:
            cls_range = f"L{cls.lineno}-L{cls.end_lineno}"
            cls_link = _url(f"{rel_prefix_to_repo_root}{mod.repo_path}#{cls_range}")
            dec_str = f" `{' '.join(cls.decorators)}`" if cls.decorators else ""
            bases_str = f"({', '.join(cls.bases)})" if cls.bases else ""
            summary_title = (
                f"<strong>class {cls.name}{cls.type_params}{bases_str}</strong> "
                f"<code>{cls.kind}</code> <code>{cls_range}</code>"
            )
            lines.extend(["<details open>", f"<summary>{summary_title}</summary>", ""])
            lines.append(f"Source: [{cls.name} ({cls_range})]({cls_link}){dec_str}")
            if cls.doc.summary:
                lines.extend(["", f"> {cls.doc.summary}"])
            lines.append("")

            if cls.enum_members:
                lines.append("| Enum Member | Value |")
                lines.append("| :--- | :--- |")
                for mname, mval in cls.enum_members:
                    lines.append(f"| `{mname}` | `{mval}` |")
                lines.append("")

            if cls.fields:
                lines.append("| Field | Type | Default | Description |")
                lines.append("| :--- | :--- | :--- | :--- |")
                for field in cls.fields:
                    default_str = f"`{field.default}`" if field.default is not None else "required"
                    desc_str = field.doc or "none"
                    f_link = _url(f"{rel_prefix_to_repo_root}{mod.repo_path}#L{field.lineno}")
                    lines.append(
                        f"| [`{field.name}`]({f_link}) | `{field.annotation}` "
                        f"| {default_str} | {desc_str} |"
                    )
                lines.append("")

            if cls.compositions:
                comp_str = ", ".join(f"`{fn} -> {tc}`" for fn, tc in cls.compositions)
                lines.append(f"* **Compositions:** {comp_str}")
                lines.append("")

            if cls.methods:
                lines.append("#### Methods")
                lines.append("")
                for m in cls.methods:
                    lines.extend(_render_callable_bullet(m, mod, rel_prefix_to_repo_root))
                lines.append("")

            lines.extend(["</details>", ""])

        if mod.functions:
            lines.append("#### Module Functions")
            lines.append("")
            for fn in mod.functions:
                lines.extend(_render_callable_bullet(fn, mod, rel_prefix_to_repo_root))
            lines.append("")

    return "\n".join(lines)


def _render_callable_bullet(
    fn: object,
    mod: ModuleSnapshot,
    rel_prefix_to_repo_root: str,
) -> list[str]:
    """Render a Markdown bullet entry for one function or method with source links.

    Args:
        fn: `FunctionInfo` instance to format.
        mod: Owning `ModuleSnapshot` supplying repository path.
        rel_prefix_to_repo_root: Relative path prefix to the repository root.

    Returns:
        List of Markdown lines covering signature, docstrings, calls, raises, and comments.

    Raises:
        AssertionError: If `fn` is not a `FunctionInfo` instance.
    """
    from .models import FunctionInfo

    # Format clickable line-range header and optional structured docstring/call sections
    assert isinstance(fn, FunctionInfo)
    rng = f"L{fn.lineno}-L{fn.end_lineno}"
    link = _url(f"{rel_prefix_to_repo_root}{mod.repo_path}#{rng}")
    decs = f" `{' '.join(fn.decorators)}`" if fn.decorators else ""
    out = [f"* [`{fn.signature}`]({link}) (`{rng}`, `CC={fn.complexity}`){decs}"]
    if fn.doc.summary:
        out.append(f"  * **Doc:** {fn.doc.summary}")
    if fn.doc.args:
        args_str = "; ".join(f"`{k}`: {v}" for k, v in fn.doc.args.items())
        out.append(f"  * **Args:** {args_str}")
    if fn.doc.returns:
        out.append(f"  * **Returns:** {fn.doc.returns}")
    if fn.doc.raises:
        doc_raises = "; ".join(f"`{k}`: {v}" for k, v in fn.doc.raises.items())
        out.append(f"  * **Doc Raises:** {doc_raises}")
    if fn.calls:
        out.append(f"  * **Calls:** {', '.join(f'`{c}`' for c in fn.calls)}")
    if fn.raises:
        out.append(f"  * **Raises:** {', '.join(f'`{r}`' for r in fn.raises)}")
    if fn.comments:
        out.append(f"  * **Comments:** {'; '.join(fn.comments)}")
    return out


def write_commit_dossier(
    out_md: Path,
    commit: CommitInfo,
    deltas: list[SymbolDelta],
    new_snap: RepoSnapshot,
    diff_mermaid: str,
    classes_mermaid: str | None,
    behavior_mermaid: str | None,
    img_rels: dict[str, tuple[str | None, str | None]],
) -> None:
    """Write a dated per-commit Markdown dossier with diagrams, deltas, and Zoom-4 slice.

    Creates parent directories as needed and overwrites `out_md` atomically in UTF-8.

    Args:
        out_md: Destination Markdown file path.
        commit: Commit metadata and changed-file list.
        deltas: Structural Python symbol deltas introduced by `commit`.
        new_snap: Repository snapshot at `commit.sha`.
        diff_mermaid: Mermaid source for the commit diff graph.
        classes_mermaid: Optional Mermaid source for affected classes.
        behavior_mermaid: Optional Mermaid source for affected call/raise behavior.
        img_rels: Mapping of diagram keys (`diff`, `classes`, `behavior`) to
            `(rel_jpg, rel_svg)` Markdown link pairs.
    """

    # Identify populated Python modules touched by commit files or symbol deltas
    changed_py_modules = {
        mod_name
        for mod_name, mod in new_snap.modules.items()
        if any(path == mod.repo_path for _, path in commit.changed_files)
    }
    changed_py_modules |= {d.module for d in deltas if d.module in new_snap.modules}

    # Assemble commit metadata header and embedded diagram sections
    refs_str = ", ".join(f"`{r}`" for r in commit.refs) or "none"
    header = [
        f"# Commit Dossier: `{commit.file_ts} {commit.short_sha}`",
        "",
        f"* **Date:** `{commit.iso_date}`",
        f"* **Commit:** `{commit.short_sha}` (`{commit.sha}`)",
        f"* **Author:** {commit.author}",
        f"* **Summary:** {commit.subject}",
        f"* **Refs:** {refs_str}",
        f"* **Changed files:** `{len(commit.changed_files)}`; **symbol deltas:** `{len(deltas)}`",
    ]
    if commit.body:
        header.extend(
            ["", "> " + " ".join(line.strip() for line in commit.body.splitlines() if line.strip())]
        )
    header.append("")

    diff_jpg, diff_svg = img_rels.get("diff", (None, None))
    cls_jpg, cls_svg = img_rels.get("classes", (None, None))
    beh_jpg, beh_svg = img_rels.get("behavior", (None, None))

    sections: list[str] = [*header]
    sections.extend(
        _diagram_section(
            "Commit Diff Graph",
            diff_mermaid,
            diff_jpg,
            diff_svg,
            "Color-coded structural delta introduced by this commit.",
        )
    )
    sections.extend(
        _diagram_section(
            "Affected Classes & Contracts",
            classes_mermaid,
            cls_jpg,
            cls_svg,
            "Class structure of populated modules touched by this commit.",
        )
    )
    sections.extend(
        _diagram_section(
            "Affected Behavior (Calls & Raises)",
            behavior_mermaid,
            beh_jpg,
            beh_svg,
            "Internal call graph and exception edges of touched modules.",
        )
    )

    # Append symbol delta table and full changed-files inventory
    sections.extend(["## Symbol Delta Table", ""])
    if deltas:
        sections.append("| Status | Module | Kind | Symbol | Summary | Detail |")
        sections.append("| :---: | :--- | :--- | :--- | :--- | :--- |")
        for d in deltas:
            badge = {"added": "+", "modified": "~", "removed": "-"}[d.change]
            sections.append(
                f"| `{badge}` | `{d.module}` | `{d.kind}` | `{d.symbol}` "
                f"| {d.summary or 'none'} | `{d.detail}` |"
            )
    else:
        sections.append("_No Python symbol deltas under `src/scx/` in this commit._")
    sections.append("")

    sections.extend(["## Changed Files", ""])
    if commit.changed_files:
        sections.append("| Status | File |")
        sections.append("| :---: | :--- |")
        for st, rp in commit.changed_files:
            sections.append(f"| `{st}` | `{rp}` |")
    else:
        sections.append("_None_")
    sections.append("")

    # Embed Zoom-4 symbol slice scoped to touched populated modules
    populated_changed = {
        m for m in changed_py_modules if m in new_snap.modules and new_snap.modules[m].is_populated
    }
    if populated_changed:
        sections.extend(["## Zoom-4 Deep Symbol Slice (Touched Modules)", ""])
        sections.append(
            render_zoom4_atlas(new_snap, "../../../../", only_modules=populated_changed)
        )

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(sections), encoding="utf-8")


def write_history_index(
    out_md: Path,
    range_label: str,
    history_entries: list[dict[str, object]],
    lineage: dict[tuple[str, str, str], dict[str, str]],
    timeline_mermaid: str | None,
    growth_mermaid: str | None,
    img_rels: dict[str, tuple[str | None, str | None]],
) -> None:
    """Write `history/INDEX.md` containing timeline, growth chart, snapshots, and lineage.

    Creates parent directories as needed and writes UTF-8 Markdown to `out_md`.

    Args:
        out_md: Destination path for the history index Markdown file.
        range_label: Human-readable Git revision range label (e.g. `root..HEAD`).
        history_entries: Chronologically ordered commit summary dictionaries.
        lineage: Cumulative symbol lineage table keyed by `(module, kind, symbol)`.
        timeline_mermaid: Optional Mermaid source for the evolution timeline.
        growth_mermaid: Optional Mermaid source for the symbol/test growth chart.
        img_rels: Mapping of diagram keys (`timeline`, `growth`) to image links.
    """

    # Render index header with embedded evolution timeline and growth charts
    tl_jpg, tl_svg = img_rels.get("timeline", (None, None))
    gr_jpg, gr_svg = img_rels.get("growth", (None, None))

    sections = [
        f"# Code Atlas History (`{range_label}`)",
        "",
        f"Tracked `{len(history_entries)}` commits and `{len(lineage)}` unique code symbols.",
        "",
    ]
    sections.extend(_diagram_section("Evolution Timeline", timeline_mermaid, tl_jpg, tl_svg))
    sections.extend(_diagram_section("Codebase Growth", growth_mermaid, gr_jpg, gr_svg))

    # Render chronological snapshot table linking to each commit dossier
    sections.extend(
        [
            "## Dated Snapshots",
            "",
            "| Date | Commit | Refs | Delta (`+`/`~`/`-`) | Symbols | Tests | Summary | Dossier |",
            "| :--- | :---: | :--- | :---: | :---: | :---: | :--- | :--- |",
        ]
    )
    for entry in history_entries:
        folder = str(entry["folder_name"])
        md_name = f"{folder}.md"
        link = f"[{folder}]({_url(f'{folder}/{md_name}')})"
        refs = str(entry["refs_str"])
        sections.append(
            f"| `{entry['file_ts']}` | `{entry['short_sha']}` | {refs} "
            f"| `+{entry['added']} / ~{entry['modified']} / -{entry['removed']}` "
            f"| `{entry['total_symbols']}` | `{entry['total_tests']}` "
            f"| {entry['subject']} | {link} |"
        )
    sections.append("")

    # Render cumulative symbol lineage table sorted by module, kind, and name
    sections.extend(
        [
            "## Symbol Lineage",
            "",
            "| Module | Kind | Symbol | State | Summary | Created | Last Change |",
            "| :--- | :--- | :--- | :---: | :--- | :--- | :--- |",
        ]
    )
    for (mod, kind, sym), info in sorted(lineage.items()):
        created = f"`{info['created_ts']}` (`{info['created_sha']}`)"
        last = f"`{info['last_ts']}` (`{info['last_sha']}`): {info['last_subject'][:56]}"
        sections.append(
            f"| `{mod}` | `{kind}` | `{sym}` | `{info['state']}` "
            f"| {info['summary'] or 'none'} | {created} | {last} |"
        )
    sections.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(sections), encoding="utf-8")


def write_latest_atlas(
    out_md: Path,
    snap: RepoSnapshot,
    head_label: str,
    strategic_mermaid: str | None,
    deps_mermaid: str | None,
    classes_mermaid: str | None,
    behavior_mermaid: str | None,
    img_rels: dict[str, tuple[str | None, str | None]],
) -> None:
    """Write `latest/CODE_ATLAS.md` spanning Zoom 0 through Zoom 4 views.

    Creates parent directories as needed and writes UTF-8 Markdown to `out_md`.

    Args:
        out_md: Destination path for the latest atlas Markdown file.
        snap: Latest repository snapshot.
        head_label: Short commit SHA or ref label displayed in the header.
        strategic_mermaid: Optional Zoom-0 strategic Mermaid markup.
        deps_mermaid: Optional Zoom-1 dependency graph Mermaid markup.
        classes_mermaid: Optional Zoom-2 class diagram Mermaid markup.
        behavior_mermaid: Optional Zoom-3 behavior call graph Mermaid markup.
        img_rels: Mapping of keys (`strategic`, `deps`, `classes`, `behavior`) to image links.
    """

    # Compute headline repository totals across populated modules and test suites
    total_loc = sum(m.loc for m in snap.modules.values())
    pop_mods = [m for m in snap.modules.values() if m.is_populated]

    # Sum total tests across discovered test modules
    total_tests = sum(t.test_count for t in snap.tests)
    total_classes = sum(len(m.classes) for m in pop_mods)
    total_methods = sum(len(c.methods) for m in pop_mods for c in m.classes)
    total_funcs = sum(len(m.functions) for m in pop_mods)

    sections = [
        f"# SCX Latest 4-Zoom Code Atlas (`{head_label}`)",
        "",
        (
            f"Modules: `{len(snap.modules)}` (`{len(pop_mods)}` populated) | "
            f"LOC: `{total_loc}` | Classes: `{total_classes}` | "
            f"Methods: `{total_methods}` | Functions: `{total_funcs}` | "
            f"Tests: `{total_tests}`"
        ),
        "",
    ]
    st_jpg, st_svg = img_rels.get("strategic", (None, None))
    dp_jpg, dp_svg = img_rels.get("deps", (None, None))
    cl_jpg, cl_svg = img_rels.get("classes", (None, None))
    bh_jpg, bh_svg = img_rels.get("behavior", (None, None))

    sections.extend(
        _diagram_section("Zoom 0 — Strategic Hub-and-Spoke View", strategic_mermaid, st_jpg, st_svg)
    )
    sections.extend(
        _diagram_section("Zoom 1 — Module & Dependency Graph", deps_mermaid, dp_jpg, dp_svg)
    )
    sections.extend(
        _diagram_section(
            "Zoom 2 — Classes, Fields, Enums & Compositions", classes_mermaid, cl_jpg, cl_svg
        )
    )
    sections.extend(
        _diagram_section(
            "Zoom 3 — Behavioral Call Graph & Raised Exceptions", behavior_mermaid, bh_jpg, bh_svg
        )
    )
    sections.extend(
        [
            "## Zoom 4 — Deep Clickable Symbol Atlas",
            "",
            render_zoom4_atlas(snap, "../../../"),
        ]
    )

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(sections), encoding="utf-8")


def write_strategic_overview(
    out_md: Path,
    snap: RepoSnapshot,
    head_label: str,
    history_entries: list[dict[str, object]],
    strategic_mermaid: str | None,
    timeline_mermaid: str | None,
    growth_mermaid: str | None,
    img_rels: dict[str, tuple[str | None, str | None]],
) -> None:
    """Write `strategic/STRATEGIC_OVERVIEW.md` with context readiness and traceability.

    Creates parent directories as needed and writes UTF-8 Markdown to `out_md`.

    Args:
        out_md: Destination path for the strategic overview Markdown file.
        snap: Latest repository snapshot.
        head_label: Short commit SHA or ref label displayed in the header.
        history_entries: Chronologically ordered commit summary dictionaries.
        strategic_mermaid: Optional Hub-and-Spoke context diagram markup.
        timeline_mermaid: Optional evolution timeline markup.
        growth_mermaid: Optional growth chart markup.
        img_rels: Mapping of keys (`strategic`, `timeline`, `growth`) to image links.
    """

    # Aggregate per-context readiness counts for the strategic matrix table
    context_rows: dict[str, dict[str, int]] = {}
    for mod in snap.modules.values():
        row = context_rows.setdefault(
            mod.context,
            {"files": 0, "populated": 0, "classes": 0, "methods": 0, "funcs": 0, "loc": 0},
        )
        row["files"] += 1
        row["populated"] += 1 if mod.is_populated else 0
        row["classes"] += len(mod.classes)
        row["methods"] += sum(len(c.methods) for c in mod.classes)
        row["funcs"] += len(mod.functions)
        row["loc"] += mod.loc

    # Render strategic header and embedded overview diagrams
    total_tests = sum(t.test_count for t in snap.tests)
    sections = [
        f"# SCX Strategic Overview (`{head_label}`)",
        "",
        (
            f"Commits tracked: `{len(history_entries)}` | "
            f"ADRs: `{len(snap.adr_files)}` | "
            f"Specs: `{len(snap.spec_files)}` | "
            f"Total tests: `{total_tests}`"
        ),
        "",
    ]

    # Extract strategic overview image links
    st_jpg, st_svg = img_rels.get("strategic", (None, None))
    tl_jpg, tl_svg = img_rels.get("timeline", (None, None))
    gr_jpg, gr_svg = img_rels.get("growth", (None, None))

    sections.extend(
        _diagram_section(
            "Hub-and-Spoke Context Health",
            strategic_mermaid,
            st_jpg,
            st_svg,
            "Green boxes represent contexts with implemented symbols; gray boxes are scaffolds.",
        )
    )
    sections.extend(_diagram_section("Evolution Timeline", timeline_mermaid, tl_jpg, tl_svg))
    sections.extend(_diagram_section("Codebase Growth", growth_mermaid, gr_jpg, gr_svg))

    sections.extend(
        [
            "## Bounded Context Readiness Matrix",
            "",
            "| Context | Files | Populated | Classes | Methods | Functions | LOC | Status |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
    )
    for ctx in sorted(context_rows):
        r = context_rows[ctx]
        status = "implemented" if r["populated"] > 0 else "scaffold"
        sections.append(
            f"| `{ctx}` | `{r['files']}` | `{r['populated']}` | `{r['classes']}` "
            f"| `{r['methods']}` | `{r['funcs']}` | `{r['loc']}` | `{status}` |"
        )
    sections.append("")

    # Render ADR and SPEC traceability link lists
    sections.extend(["## Architecture & Specification Traceability", ""])
    sections.append("### ADRs")
    for adr in snap.adr_files:
        sections.append(f"* [{Path(adr).name}]({_url(f'../../../{adr}')})")
    if not snap.adr_files:
        sections.append("* _None_")
    sections.append("")
    sections.append("### Specs")
    for spec in snap.spec_files:
        sections.append(f"* [{Path(spec).name}]({_url(f'../../../{spec}')})")
    if not snap.spec_files:
        sections.append("* _None_")
    sections.append("")

    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(sections), encoding="utf-8")


def write_master_readme(
    out_md: Path,
    head_label: str,
    commit_count: int,
    symbol_count: int,
    test_count: int,
) -> None:
    """Write `docs/diagrams/README.md` hub linking all generated views and CLI commands.

    Creates parent directories as needed and writes UTF-8 Markdown to `out_md`.

    Args:
        out_md: Destination path for the master README file.
        head_label: Short commit SHA or ref label of the latest indexed snapshot.
        commit_count: Total number of indexed commits.
        symbol_count: Total number of unique tracked code symbols.
        test_count: Total number of discovered test callables.
    """
    lines = [
        "# SCX Code Atlas — Automated Visual History",
        "",
        (
            f"Latest snapshot: `{head_label}` | "
            f"Commits indexed: `{commit_count}` | "
            f"Tracked symbols: `{symbol_count}` | "
            f"Tests: `{test_count}`"
        ),
        "",
        "## Primary Views",
        "",
        "* [Interactive 4-Axis Blueprint Cockpit](atlas.html) — Self-contained offline HTML "
        "cockpit with Blueprint Graph, Treemap, DSM Matrix, Forest-to-Leaf Tree, Analytics, "
        "Time-travel Diff, Lenses, and Zoom-4 Leaf Inspector.",
        "* [Canonical Temporal AST JSON](atlas_data.json) — Machine-readable temporal snapshot "
        'and lineage dataset (`schema_version: "1.0"`).',
        "* [Strategic Overview](strategic/STRATEGIC_OVERVIEW.md) — Hub-and-Spoke context health, "
        "readiness matrix, evolution timeline, growth chart, and ADR/SPEC links.",
        "* [Latest 4-Zoom Code Atlas](latest/CODE_ATLAS.md) — Architecture, dependencies, "
        "class contracts, behavioral call/raise graph, and clickable Zoom-4 symbol tree.",
        "* [Full Git History Index](history/INDEX.md) — Dated per-commit dossiers "
        "(`YYYY-MM-DD HH-MM-SS <hash>/`) with JPG/SVG visuals and symbol lineage.",
        "",
        "## Regeneration Commands",
        "",
        "```bash",
        "# Incremental sync (generates atlas.html, atlas_data.json, and Markdown)",
        "uv run --no-sync python scripts/run_code_atlas.py sync",
        "",
        "# Full clean rebuild from commit 1 to HEAD (add --static-images for JPG/SVG)",
        "uv run --no-sync python scripts/run_code_atlas.py rebuild",
        "",
        "# Ad-hoc diff bundle against working tree",
        "uv run --no-sync python scripts/run_code_atlas.py diff HEAD WORKTREE",
        "",
        "# Print clickable URL for atlas.html (add --launch to open browser)",
        "uv run --no-sync python scripts/run_code_atlas.py open",
        "",
        "# Periodic watcher (every 5 minutes)",
        "uv run --no-sync python scripts/run_code_atlas.py watch --interval 300",
        "",
        "# Optional git post-commit hook",
        "uv run --no-sync python scripts/run_code_atlas.py install-hook",
        "```",
        "",
    ]
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text("\n".join(lines), encoding="utf-8")
