"""Pure Mermaid diagram builders for strategic, structural, behavioral, and diff views.

Translates `RepoSnapshot`, `CommitInfo`, `SymbolDelta`, and history summary
records into sanitized Mermaid source strings (`flowchart`, `classDiagram`, and
`xychart-beta`). Depends only on `re` and `.models`, with no I/O or import side
effects. Exposes sanitizers (`safe_id`, `safe_flow_label`, `safe_class_member`)
and all `build_*` diagram generators.
"""

from __future__ import annotations

import re

from .models import CommitInfo, ModuleSnapshot, RepoSnapshot, SymbolDelta

_MERMAID_KEYWORDS = frozenset(
    {
        "end",
        "subgraph",
        "graph",
        "flowchart",
        "class",
        "classDef",
        "click",
        "style",
        "linkStyle",
        "direction",
        "default",
    }
)
_ROOT_PKG = "scx"


def safe_id(prefix: str, raw: str) -> str:
    """Convert raw text into a collision-free Mermaid node identifier."""

    # Strip non-identifier characters and prefix leading digits or Mermaid keywords
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", raw).strip("_")
    if not cleaned:
        cleaned = "item"
    candidate = f"{prefix}_{cleaned}" if prefix else cleaned
    if candidate[0].isdigit() or candidate in _MERMAID_KEYWORDS:
        candidate = f"n_{candidate}"
    return candidate


def safe_flow_label(raw: str, limit: int = 120) -> str:
    """Sanitize text for double-quoted Mermaid flowchart labels."""

    # Remove quotes, pipes, backticks, and angle brackets that break flowchart syntax
    text = (
        raw.replace('"', "'").replace("`", "").replace("|", "/").replace("<", "").replace(">", "")
    )
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 3].rstrip() + "..."
    return text


def _simplify_type_expr(raw: str) -> str:
    """Simplify complex Python typing expressions for Mermaid classDiagram compatibility."""
    text = raw.replace('"', "").replace("'", "").replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"Literal\[[^\]]*\]", "Literal", text)
    text = re.sub(r"Callable\[\[[^\]]*\],\s*[^\]]+\]", "Callable", text)
    text = re.sub(r"Callable\[[^\]]*\]", "Callable", text)

    # Collapse nested brackets to outer generic name or simple ~T~ syntax
    if "[" in text and "]" in text and text.count("[") == 1 and "," not in text:
        text = text.replace("[", "~").replace("]", "~")
    elif "[" in text:
        text = re.sub(r"\[[^\]]*\]", "", text)
    text = text.replace("(", "").replace(")", "").replace("|", " or ")
    return re.sub(r"\s+", " ", text).strip()


def safe_class_member(raw: str) -> str:
    """Sanitize a field or method signature line for Mermaid classDiagram."""
    text = raw.replace('"', "").replace("'", "").replace("->", ":").replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()

    # Simplify Literal[...] and Callable[...] inside parameter/return lists
    text = re.sub(r"Literal\[[^\]]*\]", "Literal", text)
    text = re.sub(r"Callable\[\[[^\]]*\],\s*[^\],)]+\]", "Callable", text)
    text = re.sub(r"Callable\[[^\]]*\]", "Callable", text)

    # Remove quotes and collapse simple generics
    text = text.replace("[", "~").replace("]", "~")
    text = text.replace("{", "").replace("}", "").replace(";", ",")
    if len(text) > 96:
        text = text[:93].rstrip() + "..."
    return text


def card_label(title: str, subtitle: str = "", title_limit: int = 56, sub_limit: int = 64) -> str:
    """Build an escaped two-line HTML card label (bold title + muted subtitle)."""
    t_clean = safe_flow_label(title, limit=title_limit)
    if not subtitle:
        return f"<b>{t_clean}</b>"
    s_clean = safe_flow_label(subtitle, limit=sub_limit)
    return f"<b>{t_clean}</b><br/><span style='font-size:11px;opacity:0.78'>{s_clean}</span>"


def _truncate(text: str, limit: int = 48) -> str:
    """Truncate text cleanly."""
    clean = re.sub(r"\s+", " ", text).strip()
    return clean if len(clean) <= limit else clean[: limit - 3].rstrip() + "..."


def build_strategic_contexts_diagram(snap: RepoSnapshot) -> str | None:
    """Build a Hub-and-Spoke Mermaid flowchart showing context health and dependencies.

    Args:
        snap: Repository snapshot whose modules are aggregated by Bounded Context.

    Returns:
        Mermaid `flowchart TD` markup, or None when `snap.modules` is empty.
    """
    if not snap.modules:
        return None

    # Aggregate per-context symbol metrics and cross-context dependency edges
    context_stats: dict[str, dict[str, int]] = {}
    context_edges: set[tuple[str, str]] = set()
    for mod in snap.modules.values():
        stats = context_stats.setdefault(
            mod.context,
            {"files": 0, "classes": 0, "funcs": 0, "methods": 0, "loc": 0, "populated": 0},
        )
        stats["files"] += 1
        stats["classes"] += len(mod.classes)
        stats["funcs"] += len(mod.functions)
        stats["methods"] += sum(len(c.methods) for c in mod.classes)
        stats["loc"] += mod.loc
        if mod.is_populated:
            stats["populated"] += 1
        for imp in mod.internal_imports:
            target_mod = snap.modules.get(imp)
            if target_mod and target_mod.context != mod.context:
                context_edges.add((mod.context, target_mod.context))

    # Group contexts into architectural Hub-and-Spoke zones
    zones: dict[str, list[str]] = {
        "Kernel & Contracts": [],
        "Bounded Contexts": [],
        "Thin Exporters": [],
        "Runtime Shell": [],
    }
    for ctx in sorted(context_stats):
        if ctx in {"shared_kernel", "contracts"}:
            zones["Kernel & Contracts"].append(ctx)
        elif ctx in {"pes_export", "compendium_export"}:
            zones["Thin Exporters"].append(ctx)
        elif ctx in {"config", "presentation", _ROOT_PKG}:
            zones["Runtime Shell"].append(ctx)
        else:
            zones["Bounded Contexts"].append(ctx)

    # Emit Mermaid subgraphs with semantic blueprint pastel palette
    lines = [
        "flowchart TD",
        "    classDef kernel fill:#fef3c7,stroke:#f59e0b,color:#451a03",
        "    classDef contracts fill:#f3e8ff,stroke:#a855f7,color:#3b0764",
        "    classDef runtime fill:#e0f2fe,stroke:#3b82f6,color:#0f172a",
        "    classDef active fill:#dcfce7,stroke:#22c55e,color:#14532d",
        "    classDef exporter fill:#ccfbf1,stroke:#14b8a6,color:#134e4a",
        "    classDef stub fill:#f8fafc,stroke:#94a3b8,stroke-dasharray:4 3,color:#475569",
    ]
    for zone_name, ctx_list in zones.items():
        if not ctx_list:
            continue
        lines.append(f'    subgraph {safe_id("zone", zone_name)}["{safe_flow_label(zone_name)}"]')
        for ctx in ctx_list:
            st = context_stats[ctx]
            if st["populated"] == 0:
                cls_name = "stub"
            elif ctx == "shared_kernel":
                cls_name = "kernel"
            elif ctx == "contracts":
                cls_name = "contracts"
            elif ctx in {"config", "presentation", _ROOT_PKG}:
                cls_name = "runtime"
            elif ctx in {"pes_export", "compendium_export"}:
                cls_name = "exporter"
            else:
                cls_name = "active"
            sub = (
                f"{st['files']} files • {st['classes']}c {st['funcs']}fn "
                f"{st['methods']}m • {st['loc']} LOC"
            )
            lines.append(f'        {safe_id("ctx", ctx)}["{card_label(ctx, sub)}"]:::{cls_name}')
        lines.append("    end")

    for src_ctx, dst_ctx in sorted(context_edges):
        lines.append(f"    {safe_id('ctx', src_ctx)} --> {safe_id('ctx', dst_ctx)}")

    return "\n".join(lines)


def build_dependency_graph(snap: RepoSnapshot, include_empty: bool = False) -> str | None:
    """Build a Zoom-1 module dependency graph grouped inside Bounded Context subgraphs.

    Args:
        snap: Repository snapshot to inspect.
        include_empty: When True, include unpopulated scaffold modules as stub nodes.

    Returns:
        Mermaid `flowchart TD` markup, or None if no modules match the filter.
    """

    # Filter modules and bucket them by bounded context for grouped subgraphs
    mods = {name: mod for name, mod in snap.modules.items() if include_empty or mod.is_populated}
    if not mods:
        return None

    # Group filtered modules by bounded context
    groups: dict[str, list[ModuleSnapshot]] = {}
    for mod in sorted(mods.values(), key=lambda m: m.module_name):
        groups.setdefault(mod.context, []).append(mod)

    # Emit module nodes grouped inside bounded-context subgraphs
    lines = [
        "flowchart TD",
        "    classDef populated fill:#e0f2fe,stroke:#3b82f6,color:#0f172a",
        "    classDef kernel fill:#fef3c7,stroke:#f59e0b,color:#451a03",
        "    classDef stub fill:#f8fafc,stroke:#94a3b8,stroke-dasharray:4 3,color:#475569",
    ]
    for ctx in sorted(groups):
        lines.append(f'    subgraph {safe_id("grp", ctx)}["{safe_flow_label(ctx)}"]')
        for mod in groups[ctx]:
            short = mod.module_name.removeprefix(f"{_ROOT_PKG}.")
            n_c = len(mod.classes)
            n_f = len(mod.functions)
            n_t = len(mod.type_aliases)
            if not mod.is_populated:
                style = "stub"
            elif mod.context == "shared_kernel":
                style = "kernel"
            else:
                style = "populated"
            sub = f"{n_c}c / {n_f}f / {n_t}t • {mod.loc} LOC"
            lines.append(
                f'        {safe_id("mod", mod.module_name)}["{card_label(short, sub)}"]:::{style}'
            )
        lines.append("    end")

    # Emit directed intra-snapshot import edges excluding self-loops
    for mod in sorted(mods.values(), key=lambda m: m.module_name):
        for imp in mod.internal_imports:
            if imp in mods and imp != mod.module_name:
                lines.append(f"    {safe_id('mod', mod.module_name)} --> {safe_id('mod', imp)}")

    return "\n".join(lines)


def build_class_diagram(
    snap: RepoSnapshot,
    only_modules: set[str] | None = None,
) -> str | None:
    """Build a Zoom-2 Mermaid `classDiagram` with stereotypes, members, and relations.

    Args:
        snap: Repository snapshot providing class and module-function definitions.
        only_modules: Optional whitelist of dotted module names to include.

    Returns:
        Mermaid `classDiagram` markup including deduplicated inheritance and
        composition arrows, or None if no populated modules match.
    """

    # Select populated modules matching optional filter set
    target_mods = [
        mod
        for name, mod in sorted(snap.modules.items())
        if mod.is_populated and (only_modules is None or name in only_modules)
    ]
    if not target_mods:
        return None

    all_class_names = {cls.name for mod in snap.modules.values() for cls in mod.classes}
    lines = ["classDiagram"]
    relations: list[str] = []

    # Render class boxes with stereotypes, members, and collect inheritance/composition edges
    for mod in target_mods:
        for cls in mod.classes:
            lines.append(f"    class {cls.name} {{")
            if cls.kind != "class":
                lines.append(f"        <<{cls.kind}>>")
            for member_name, member_val in cls.enum_members:
                val_clean = member_val.replace('"', "").replace("'", "")
                lines.append(f"        +{member_name} = {val_clean}")
            for field in cls.fields:
                ftype = _simplify_type_expr(field.annotation)
                lines.append(f"        +{field.name}: {ftype}")
            for method in cls.methods:
                sig_no_def = method.signature.removeprefix("async def ").removeprefix("def ")
                lines.append(f"        +{safe_class_member(sig_no_def)}")
            lines.append("    }")

            for base in cls.bases:
                base_head = base.split("[", 1)[0].split(".")[-1]
                if base_head in all_class_names and base_head != cls.name:
                    relations.append(f"    {base_head} <|-- {cls.name}")
            for field_name, target_cls in cls.compositions:
                if target_cls in all_class_names and target_cls != cls.name:
                    relations.append(f"    {cls.name} *-- {target_cls} : {field_name}")

        if mod.functions or mod.type_aliases:
            mod_box = safe_id("mod", mod.module_name.split(".")[-1]) + "_fns"
            lines.append(f"    class {mod_box} {{")
            lines.append("        <<module>>")
            for ta in mod.type_aliases:
                val_clean = _simplify_type_expr(ta.value)
                lines.append(f"        +type {ta.name} = {val_clean}")
            for fn in mod.functions:
                sig_no_def = fn.signature.removeprefix("async def ").removeprefix("def ")
                lines.append(f"        +{safe_class_member(sig_no_def)}")
            lines.append("    }")

    # Deduplicate and append inheritance and composition relationship arrows
    seen_rel: set[str] = set()
    for rel in relations:
        if rel not in seen_rel:
            seen_rel.add(rel)
            lines.append(rel)

    return "\n".join(lines)


def build_behavior_call_graph(
    snap: RepoSnapshot,
    only_modules: set[str] | None = None,
) -> str | None:
    """Build a Zoom-3 behavioral flowchart mapping callables to internal calls and raises.

    Args:
        snap: Repository snapshot providing functions, methods, calls, and raises.
        only_modules: Optional whitelist of dotted module names to include.

    Returns:
        Mermaid `flowchart LR` markup with deduplicated call/raise edges, or None
        when no matching callables or edges exist.
    """
    target_mods = [
        mod
        for name, mod in sorted(snap.modules.items())
        if (mod.classes or mod.functions) and (only_modules is None or name in only_modules)
    ]
    if not target_mods:
        return None

    # Index all known module functions and methods for internal call-edge resolution
    known_callables: dict[str, str] = {}
    for mod in snap.modules.values():
        for fn in mod.functions:
            known_callables[fn.name] = safe_id("fn", f"{mod.module_name}_{fn.name}")
        for cls in mod.classes:
            for method in cls.methods:
                key = f"{cls.name}.{method.name}"
                known_callables[key] = safe_id("fn", f"{mod.module_name}_{key}")

    lines = [
        "flowchart LR",
        "    classDef callable fill:#e0f2fe,stroke:#3b82f6,color:#0f172a",
        "    classDef raises fill:#ffe4e6,stroke:#f43f5e,color:#881337",
        "    classDef ext fill:#f8fafc,stroke:#94a3b8,color:#475569",
    ]
    edges: list[str] = []
    exc_nodes: dict[str, str] = {}
    has_any_edge = False

    # Emit per-module subgraphs and collect internal call and raised exception edges
    for mod in target_mods:
        short_mod = mod.module_name.removeprefix(f"{_ROOT_PKG}.")
        mod_fns = list(mod.functions)
        for cls in mod.classes:
            mod_fns.extend(cls.methods)
        if not mod_fns:
            continue

        lines.append(
            f'    subgraph {safe_id("bg", mod.module_name)}["{safe_flow_label(short_mod)}"]'
        )
        for fn in mod_fns:
            nid = safe_id("fn", f"{mod.module_name}_{fn.qualified_name}")
            sub = f"CC={fn.complexity}" + (f" • {fn.doc.summary}" if fn.doc.summary else "")
            lbl = card_label(f"{fn.qualified_name}()", sub, sub_limit=42)
            lines.append(f'        {nid}["{lbl}"]:::callable')
            for call in fn.calls:
                target_id = known_callables.get(call)
                if target_id and target_id != nid:
                    edges.append(f"    {nid} -->|calls| {target_id}")
                    has_any_edge = True
            for exc in fn.raises:
                exc_name = exc.split("(", 1)[0]
                if exc_name not in exc_nodes:
                    exc_nodes[exc_name] = safe_id("exc", exc_name)
                edges.append(f"    {nid} -->|raises| {exc_nodes[exc_name]}")
                has_any_edge = True
        lines.append("    end")

    # Emit deduplicated edges or drop graph if no call/raise relationships exist
    for exc_name, exc_id in sorted(exc_nodes.items()):
        lines.append(f'    {exc_id}(["raises {safe_flow_label(exc_name)}"]):::raises')

    if not has_any_edge and len(lines) <= 4:
        return None

    seen_edges: set[str] = set()
    for edge in edges:
        if edge not in seen_edges:
            seen_edges.add(edge)
            lines.append(edge)

    return "\n".join(lines)


def build_commit_diff_diagram(
    commit: CommitInfo,
    deltas: list[SymbolDelta],
    old_snap: RepoSnapshot | None,
    new_snap: RepoSnapshot,
) -> str:
    """Build a color-coded commit diff flowchart, falling back to changed files if needed.

    Always returns a non-empty Mermaid `flowchart LR` even for docs, tests, or
    configuration-only commits with zero Python AST deltas. Caps oversized per-module
    symbol lists at 12 nodes and per-directory file lists at 10 nodes for readability.

    Args:
        commit: Commit metadata and changed file list.
        deltas: Structural Python symbol deltas produced for `commit`.
        old_snap: Unused baseline snapshot kept for builder signature symmetry.
        new_snap: Unused target snapshot kept for builder signature symmetry.

    Returns:
        Non-empty Mermaid `flowchart LR` markup.
    """
    del old_snap, new_snap
    lines = [
        "flowchart LR",
        "    classDef commit fill:#1e293b,stroke:#0f172a,color:#ffffff",
        "    classDef added fill:#dcfce7,stroke:#22c55e,color:#14532d",
        "    classDef modified fill:#fef3c7,stroke:#f59e0b,color:#451a03",
        "    classDef removed fill:#ffe4e6,stroke:#f43f5e,color:#881337",
        "    classDef meta fill:#f3e8ff,stroke:#a855f7,color:#3b0764",
    ]
    root_id = safe_id("commit", commit.short_sha)
    lines.append(
        f'    {root_id}["{card_label(commit.short_sha, _truncate(commit.subject, 52))}"]:::commit'
    )

    # Render AST symbol deltas grouped by module, capping oversized lists per module
    if deltas:
        by_mod: dict[str, list[SymbolDelta]] = {}
        for delta in deltas:
            by_mod.setdefault(delta.module, []).append(delta)
        for mod_name in sorted(by_mod):
            mod_deltas = by_mod[mod_name]
            mod_node = safe_id("dmod", mod_name)
            short_mod = mod_name.removeprefix(f"{_ROOT_PKG}.")
            lines.append(f'    {mod_node}["{card_label(short_mod)}"]:::meta')
            lines.append(f"    {root_id} --> {mod_node}")
            shown = 0
            for d in mod_deltas:
                if d.kind == "method" and any(
                    x.kind == "class" and x.change == d.change and d.symbol.startswith(x.symbol)
                    for x in mod_deltas
                ):
                    continue
                if shown >= 12:
                    extra_id = safe_id("more", mod_name)
                    remaining = len(mod_deltas) - shown
                    lines.append(
                        f'    {extra_id}["{card_label(f"+{remaining} more symbols")}"]:::meta'
                    )
                    lines.append(f"    {mod_node} --> {extra_id}")
                    break
                badge = {"added": "+", "modified": "~", "removed": "-"}[d.change]
                sym_node = safe_id("dsym", f"{mod_name}_{d.kind}_{d.symbol}_{d.change}")
                title = f"{badge} {d.kind} {d.symbol}"
                sub = _truncate(d.summary, 42) if d.summary else ""
                lines.append(f'    {sym_node}["{card_label(title, sub)}"]:::{d.change}')
                lines.append(f"    {mod_node} --> {sym_node}")
                shown += 1
        return "\n".join(lines)

    # Fallback for docs/tests/config-only commits so every commit has a rich visual map
    grouped_files: dict[str, list[tuple[str, str]]] = {}
    for status, repo_path in commit.changed_files:
        top = repo_path.split("/", 1)[0] if "/" in repo_path else "root"
        grouped_files.setdefault(top, []).append((status, repo_path))

    if not grouped_files:
        empty_node = safe_id("empty", commit.short_sha)
        lines.append(f'    {empty_node}["No tracked file changes"]:::meta')
        lines.append(f"    {root_id} --> {empty_node}")
        return "\n".join(lines)

    for grp in sorted(grouped_files):
        grp_files = grouped_files[grp]
        grp_node = safe_id("grp", grp)
        lines.append(f'    {grp_node}["{safe_flow_label(grp)} ({len(grp_files)} files)"]:::meta')
        lines.append(f"    {root_id} --> {grp_node}")
        for status, repo_path in grp_files[:10]:
            f_style = {"A": "added", "M": "modified", "D": "removed"}.get(status, "modified")
            f_node = safe_id("f", f"{status}_{repo_path}")
            f_label = f"[{status}] {repo_path}"
            lines.append(f'    {f_node}["{safe_flow_label(f_label)}"]:::{f_style}')
            lines.append(f"    {grp_node} --> {f_node}")
        if len(grp_files) > 10:
            rem_node = safe_id("fmore", grp)
            lines.append(f'    {rem_node}["+{len(grp_files) - 10} more files"]:::meta')
            lines.append(f"    {grp_node} --> {rem_node}")

    return "\n".join(lines)


def build_evolution_timeline(history_entries: list[dict[str, object]]) -> str | None:
    """Build a chronological commit timeline flowchart color-coded by Conventional Commit.

    Args:
        history_entries: Chronologically ordered commit summary dictionaries.

    Returns:
        Mermaid `flowchart LR` markup linking sequential commits, or None if empty.
    """
    if not history_entries:
        return None

    lines = [
        "flowchart LR",
        "    classDef feat fill:#dcfce7,stroke:#22c55e,color:#14532d",
        "    classDef docs fill:#e0f2fe,stroke:#3b82f6,color:#0f172a",
        "    classDef test fill:#fef3c7,stroke:#f59e0b,color:#451a03",
        "    classDef other fill:#f1f5f9,stroke:#94a3b8,color:#334155",
    ]

    # Build linked timeline nodes color-coded by Conventional Commit prefix
    prev_id: str | None = None
    for entry in history_entries:
        sha = str(entry["short_sha"])
        ts = str(entry["file_ts"])
        subject = str(entry["subject"])
        n_add = int(str(entry["added"]))
        n_mod = int(str(entry["modified"]))
        n_rem = int(str(entry["removed"]))
        subj_low = subject.lower()
        if subj_low.startswith("feat"):
            style = "feat"
        elif subj_low.startswith("docs"):
            style = "docs"
        elif subj_low.startswith("test"):
            style = "test"
        else:
            style = "other"
        nid = safe_id("c", sha)
        title = f"{sha} • {ts}"
        sub = f"{_truncate(subject, 34)} (+{n_add}/~{n_mod}/-{n_rem})"
        lines.append(f'    {nid}["{card_label(title, sub)}"]:::{style}')
        if prev_id is not None:
            lines.append(f"    {prev_id} --> {nid}")
        prev_id = nid

    return "\n".join(lines)


def build_growth_chart(history_entries: list[dict[str, object]]) -> str | None:
    """Build an `xychart-beta` diagram plotting total symbols and tests across commits.

    Args:
        history_entries: Chronologically ordered commit summary dictionaries.

    Returns:
        Mermaid `xychart-beta` markup when at least two commits are present, else None.
    """
    if len(history_entries) < 2:
        return None

    # Extract symbol and test counts and compute padded y-axis ceiling
    labels = [f'"{entry["short_sha"]}"' for entry in history_entries]
    symbols = [int(str(entry["total_symbols"])) for entry in history_entries]
    tests = [int(str(entry["total_tests"])) for entry in history_entries]
    y_max = max(max(symbols), max(tests), 10)
    y_top = int(y_max * 1.15) + 5

    lines = [
        "xychart-beta",
        '    title "Codebase Evolution (Symbols vs Tests)"',
        f"    x-axis [{', '.join(labels)}]",
        f'    y-axis "Count" 0 --> {y_top}',
        f"    bar [{', '.join(str(v) for v in symbols)}]",
        f"    line [{', '.join(str(v) for v in tests)}]",
    ]
    return "\n".join(lines)
