"""AST-level symbol diffing and cumulative historical lineage tracking.

Compares pairs of `RepoSnapshot` objects to emit deterministic `SymbolDelta`
records for added, modified, and removed modules, classes, fields, methods,
functions, and type aliases, and folds those deltas into a cumulative lineage
table. Depends solely on `.models` dataclasses, with no import side effects.
Exposes `diff_snapshots` and `update_lineage`.
"""

from __future__ import annotations

from .models import (
    ClassInfo,
    CommitInfo,
    FunctionInfo,
    ModuleSnapshot,
    RepoSnapshot,
    SymbolDelta,
    TypeAliasInfo,
)


def _summarize_callable(fn: FunctionInfo) -> str:
    """Return docstring summary or an inferred summary from calls and raises."""

    # Prefer explicit docstring summary; otherwise synthesize hint from calls and raises
    if fn.doc.summary:
        return fn.doc.summary
    parts: list[str] = []
    if fn.calls:
        parts.append("calls " + ", ".join(fn.calls[:3]))
    if fn.raises:
        short_raises = [r.split("(", 1)[0] for r in fn.raises[:2]]
        parts.append("raises " + ", ".join(short_raises))
    return "; ".join(parts) if parts else ""


def _diff_classes(
    mod_name: str,
    old_classes: dict[str, ClassInfo],
    new_classes: dict[str, ClassInfo],
) -> list[SymbolDelta]:
    """Compare classes, fields, and methods within a single module.

    Args:
        mod_name: Dotted module name owning both class dictionaries.
        old_classes: Mapping of class name to previous `ClassInfo`.
        new_classes: Mapping of class name to updated `ClassInfo`.

    Returns:
        Deterministically ordered list of `SymbolDelta` entries for changed classes,
        fields, and methods.
    """

    # Compare sorted class roster and emit added, removed, or modified class deltas
    deltas: list[SymbolDelta] = []
    for cname in sorted(set(old_classes) | set(new_classes)):
        if cname not in old_classes:
            cls = new_classes[cname]
            deltas.append(
                SymbolDelta(
                    change="added",
                    module=mod_name,
                    kind="class",
                    symbol=cname,
                    summary=cls.doc.summary,
                    detail=f"{cls.kind} L{cls.lineno}-L{cls.end_lineno}",
                )
            )
            for method in cls.methods:
                deltas.append(
                    SymbolDelta(
                        change="added",
                        module=mod_name,
                        kind="method",
                        symbol=f"{cname}.{method.name}",
                        summary=_summarize_callable(method),
                        detail=method.signature,
                    )
                )

        # Emit class removal when absent from new snapshot
        elif cname not in new_classes:
            cls = old_classes[cname]
            deltas.append(
                SymbolDelta(
                    change="removed",
                    module=mod_name,
                    kind="class",
                    symbol=cname,
                    summary=cls.doc.summary,
                    detail=f"removed {cls.kind}",
                )
            )

        # Inspect modified classes by comparing AST fingerprints before drilling into members
        else:
            oc, nc = old_classes[cname], new_classes[cname]
            if oc.ast_fingerprint == nc.ast_fingerprint:
                continue
            deltas.append(
                SymbolDelta(
                    change="modified",
                    module=mod_name,
                    kind="class",
                    symbol=cname,
                    summary=nc.doc.summary or oc.doc.summary,
                    detail=f"{nc.kind} L{nc.lineno}-L{nc.end_lineno}",
                )
            )

            # Diff class fields by name and type annotation
            old_fields = {f.name: f for f in oc.fields}
            new_fields = {f.name: f for f in nc.fields}
            for fname in sorted(set(old_fields) | set(new_fields)):
                if fname not in old_fields:
                    nf = new_fields[fname]
                    deltas.append(
                        SymbolDelta(
                            change="added",
                            module=mod_name,
                            kind="field",
                            symbol=f"{cname}.{fname}",
                            summary=nf.doc,
                            detail=f"{fname}: {nf.annotation}",
                        )
                    )
                elif fname not in new_fields:
                    of = old_fields[fname]
                    deltas.append(
                        SymbolDelta(
                            change="removed",
                            module=mod_name,
                            kind="field",
                            symbol=f"{cname}.{fname}",
                            summary=of.doc,
                            detail=f"removed {fname}: {of.annotation}",
                        )
                    )
                elif old_fields[fname].annotation != new_fields[fname].annotation:
                    nf = new_fields[fname]
                    deltas.append(
                        SymbolDelta(
                            change="modified",
                            module=mod_name,
                            kind="field",
                            symbol=f"{cname}.{fname}",
                            summary=nf.doc,
                            detail=(f"{old_fields[fname].annotation} -> {nf.annotation}"),
                        )
                    )

            # Diff class methods by name and AST fingerprint
            old_methods = {m.name: m for m in oc.methods}
            new_methods = {m.name: m for m in nc.methods}
            for mname in sorted(set(old_methods) | set(new_methods)):
                if mname not in old_methods:
                    nm = new_methods[mname]
                    deltas.append(
                        SymbolDelta(
                            change="added",
                            module=mod_name,
                            kind="method",
                            symbol=f"{cname}.{mname}",
                            summary=_summarize_callable(nm),
                            detail=nm.signature,
                        )
                    )
                elif mname not in new_methods:
                    om = old_methods[mname]
                    deltas.append(
                        SymbolDelta(
                            change="removed",
                            module=mod_name,
                            kind="method",
                            symbol=f"{cname}.{mname}",
                            summary=_summarize_callable(om),
                            detail=om.signature,
                        )
                    )
                elif old_methods[mname].ast_fingerprint != new_methods[mname].ast_fingerprint:
                    nm = new_methods[mname]
                    deltas.append(
                        SymbolDelta(
                            change="modified",
                            module=mod_name,
                            kind="method",
                            symbol=f"{cname}.{mname}",
                            summary=_summarize_callable(nm),
                            detail=nm.signature,
                        )
                    )
    return deltas


def _diff_module(
    mod_name: str,
    old_mod: ModuleSnapshot | None,
    new_mod: ModuleSnapshot | None,
) -> list[SymbolDelta]:
    """Diff AST symbols between two snapshots of a single module.

    Args:
        mod_name: Dotted module identifier.
        old_mod: Previous `ModuleSnapshot`, or None when newly added.
        new_mod: Current `ModuleSnapshot`, or None when removed.

    Returns:
        List of `SymbolDelta` entries covering scaffold creation/removal, classes,
        top-level functions, and PEP 695 type aliases.
    """

    # Emit module-level scaffold delta when an empty/unpopulated module appears or vanishes
    deltas: list[SymbolDelta] = []
    if old_mod is None and new_mod is not None:
        if not new_mod.is_populated:
            deltas.append(
                SymbolDelta(
                    change="added",
                    module=mod_name,
                    kind="module",
                    symbol=mod_name,
                    summary=new_mod.doc,
                    detail=f"scaffold ({new_mod.layer})",
                )
            )
            return deltas
    elif old_mod is not None and new_mod is None and not old_mod.is_populated:
        deltas.append(
            SymbolDelta(
                change="removed",
                module=mod_name,
                kind="module",
                symbol=mod_name,
                summary=old_mod.doc,
                detail=f"removed scaffold ({old_mod.layer})",
            )
        )
        return deltas

    # Diff classes, top-level functions, and PEP 695 type aliases in deterministic order
    old_classes: dict[str, ClassInfo] = {c.name: c for c in old_mod.classes} if old_mod else {}
    new_classes: dict[str, ClassInfo] = {c.name: c for c in new_mod.classes} if new_mod else {}
    deltas.extend(_diff_classes(mod_name, old_classes, new_classes))

    # Diff top-level module functions by AST fingerprint
    old_funcs: dict[str, FunctionInfo] = {f.name: f for f in old_mod.functions} if old_mod else {}
    new_funcs: dict[str, FunctionInfo] = {f.name: f for f in new_mod.functions} if new_mod else {}
    for fname in sorted(set(old_funcs) | set(new_funcs)):
        if fname not in old_funcs:
            nf = new_funcs[fname]
            deltas.append(
                SymbolDelta(
                    change="added",
                    module=mod_name,
                    kind="func",
                    symbol=fname,
                    summary=_summarize_callable(nf),
                    detail=nf.signature,
                )
            )
        elif fname not in new_funcs:
            of = old_funcs[fname]
            deltas.append(
                SymbolDelta(
                    change="removed",
                    module=mod_name,
                    kind="func",
                    symbol=fname,
                    summary=_summarize_callable(of),
                    detail=of.signature,
                )
            )
        elif old_funcs[fname].ast_fingerprint != new_funcs[fname].ast_fingerprint:
            nf = new_funcs[fname]
            deltas.append(
                SymbolDelta(
                    change="modified",
                    module=mod_name,
                    kind="func",
                    symbol=fname,
                    summary=_summarize_callable(nf),
                    detail=nf.signature,
                )
            )

    # Diff PEP 695 type aliases by right-hand value expression
    old_ta: dict[str, TypeAliasInfo] = {t.name: t for t in old_mod.type_aliases} if old_mod else {}
    new_ta: dict[str, TypeAliasInfo] = {t.name: t for t in new_mod.type_aliases} if new_mod else {}
    for tname in sorted(set(old_ta) | set(new_ta)):
        if tname not in old_ta:
            nt = new_ta[tname]
            deltas.append(
                SymbolDelta(
                    change="added",
                    module=mod_name,
                    kind="type",
                    symbol=tname,
                    summary=nt.value,
                    detail=f"type {tname} = {nt.value}",
                )
            )
        elif tname not in new_ta:
            ot = old_ta[tname]
            deltas.append(
                SymbolDelta(
                    change="removed",
                    module=mod_name,
                    kind="type",
                    symbol=tname,
                    summary=ot.value,
                    detail=f"removed type {tname}",
                )
            )
        elif old_ta[tname].value != new_ta[tname].value:
            nt = new_ta[tname]
            deltas.append(
                SymbolDelta(
                    change="modified",
                    module=mod_name,
                    kind="type",
                    symbol=tname,
                    summary=nt.value,
                    detail=f"{old_ta[tname].value} -> {nt.value}",
                )
            )

    return deltas


def diff_snapshots(old: RepoSnapshot | None, new: RepoSnapshot) -> list[SymbolDelta]:
    """Compute structural `SymbolDelta` records between two repository snapshots.

    Args:
        old: Baseline `RepoSnapshot`, or None when diffing an initial commit.
        new: Target `RepoSnapshot`.

    Returns:
        Deterministically ordered list of all symbol changes across the union of
        module names in `old` and `new`.
    """

    # Walk union of module names sorted alphabetically for deterministic diff output
    old_mods: dict[str, ModuleSnapshot] = old.modules if old is not None else {}
    new_mods = new.modules
    all_names = sorted(set(old_mods) | set(new_mods))
    deltas: list[SymbolDelta] = []
    for mod_name in all_names:
        deltas.extend(_diff_module(mod_name, old_mods.get(mod_name), new_mods.get(mod_name)))
    return deltas


def update_lineage(
    lineage: dict[tuple[str, str, str], dict[str, str]],
    commit: CommitInfo,
    deltas: list[SymbolDelta],
) -> None:
    """Fold symbol deltas from one commit into the cumulative lineage table in place.

    Ignores module-level scaffold deltas (`delta.kind == "module"`), initializes
    creation timestamps on first observation, and updates last-change metadata
    and `active`/`removed` state on subsequent touches.

    Args:
        lineage: Mutable table keyed by `(module, kind, symbol)`.
        commit: Commit metadata attributing the deltas.
        deltas: Structural symbol deltas introduced by `commit`.
    """

    # Skip module-level scaffold markers and update creation/last-touch metadata per symbol
    for delta in deltas:
        if delta.kind == "module":
            continue
        key = (delta.module, delta.kind, delta.symbol)
        entry = lineage.get(key)
        state = "removed" if delta.change == "removed" else "active"
        if entry is None:
            lineage[key] = {
                "summary": delta.summary,
                "created_ts": commit.file_ts,
                "created_sha": commit.short_sha,
                "last_ts": commit.file_ts,
                "last_sha": commit.short_sha,
                "last_subject": commit.subject,
                "state": state,
            }
        else:
            if delta.summary:
                entry["summary"] = delta.summary
            entry["last_ts"] = commit.file_ts
            entry["last_sha"] = commit.short_sha
            entry["last_subject"] = commit.subject
            entry["state"] = state
