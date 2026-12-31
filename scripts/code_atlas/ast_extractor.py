"""Deep Python AST extraction for classes, methods, calls, raises, docstrings, and tests.

Parses Python modules at any Git revision or live working tree into immutable
`ModuleSnapshot` and `RepoSnapshot` objects, resolving relative imports, McCabe
cyclomatic complexity, inline step comments, Google-style docstrings, and
cross-module field compositions. Depends on `ast`, `tokenize`, `.git_inspector`,
and `.models`. Exposes `parse_docstring`, `extract_module_snapshot`,
`extract_test_module`, and `build_repo_snapshot`, with no import side effects.
"""

from __future__ import annotations

import ast
import io
import re
import tokenize
from pathlib import Path

from .git_inspector import list_tree_files, read_file_at_rev
from .models import (
    EMPTY_DOC,
    ClassInfo,
    ConstantInfo,
    DocInfo,
    FieldInfo,
    FunctionInfo,
    ModuleSnapshot,
    RepoSnapshot,
    TestModuleInfo,
    TypeAliasInfo,
)

_SECTION_HEADERS = {
    "args:": "args",
    "arguments:": "args",
    "attributes:": "attributes",
    "returns:": "returns",
    "raises:": "raises",
}
_LAYER_NAMES = frozenset({"domain", "application", "infrastructure", "presentation"})
_EXPORTER_NAMES = frozenset({"pes_export", "compendium_export"})
_ENUM_BASES = frozenset({"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag"})
_SETTINGS_BASES = frozenset({"BaseSettings"})
_PROTOCOL_BASES = frozenset({"Protocol"})
_EXCEPTION_BASES = frozenset({"Exception", "BaseException", "ValueError", "RuntimeError"})
_TYPE_NAME_RE = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")


def parse_docstring(raw: str | None) -> DocInfo:
    """Parse a Google-style docstring into structured summary and section mappings.

    Scans lines in O(n) single pass, recognizing `Args:`, `Arguments:`,
    `Attributes:`, `Returns:`, and `Raises:` section headers plus multi-line
    indented continuations.

    Args:
        raw: Raw docstring text returned by `ast.get_docstring`, or None.

    Returns:
        Structured `DocInfo`, or `EMPTY_DOC` when `raw` is empty or None.
    """

    # Guard missing docstring before scanning lines
    if not raw:
        return EMPTY_DOC

    # Initialize accumulators for summary and recognized Google-style sections
    lines = [line.rstrip() for line in raw.strip().splitlines()]
    summary = ""
    args: dict[str, str] = {}
    attributes: dict[str, str] = {}
    returns_lines: list[str] = []
    raises: dict[str, str] = {}

    section: str | None = None
    last_key: str | None = None

    # Scan lines sequentially, switching section state on recognized headers
    for raw_line in lines:
        stripped = raw_line.strip()
        if not stripped:
            last_key = None
            continue
        header = _SECTION_HEADERS.get(stripped.lower())
        if header is not None:
            section = header
            last_key = None
            continue

        if section is None:
            if not summary:
                summary = stripped
            continue

        if section == "returns":
            returns_lines.append(stripped)
            continue

        target_map = {"args": args, "attributes": attributes, "raises": raises}[section]
        if ":" in stripped and (raw_line.startswith(" ") or raw_line.startswith("\t")):
            key, val = stripped.split(":", 1)
            key_clean = key.strip()
            if key_clean and " " not in key_clean:
                target_map[key_clean] = val.strip()
                last_key = key_clean
                continue
        if last_key is not None and last_key in target_map:
            target_map[last_key] = f"{target_map[last_key]} {stripped}".strip()

    return DocInfo(
        summary=summary,
        args=args,
        attributes=attributes,
        returns=" ".join(returns_lines),
        raises=raises,
    )


def _extract_comments_by_line(source: str) -> dict[int, str]:
    """Return mapping of 1-based line number to inline comment text via tokenize."""

    # Tokenize source to capture single-line comments keyed by 1-based line number
    comments: dict[int, str] = {}
    try:
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in tokens:
            if tok.type == tokenize.COMMENT:
                text = tok.string.lstrip("#").strip()
                if text:
                    comments[tok.start[0]] = text
    except tokenize.TokenError:
        return comments
    return comments


def _path_to_module(repo_path: str, src_root: Path) -> str:
    """Convert a repo-relative source file path into a dotted module name."""

    # Convert relative file path to dotted package path, dropping trailing __init__
    path = Path(repo_path)
    rel = path.relative_to(src_root.parent)
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _classify_context_and_layer(module_name: str, root_pkg: str) -> tuple[str, str]:
    """Classify a module's bounded context and architectural layer."""

    # Map known root packages and exporters first, then locate Hexagonal layer segment
    if module_name == root_pkg:
        return root_pkg, "root"
    suffix = module_name.removeprefix(f"{root_pkg}.")
    parts = suffix.split(".")
    context = parts[0]
    if context == "shared_kernel":
        return context, "shared_kernel"
    if context == "contracts":
        return context, "contracts"
    if context == "config":
        return context, "config"
    if context == "presentation":
        return context, "presentation"
    if context in _EXPORTER_NAMES:
        return context, "exporter"
    for part in parts[1:]:
        if part in _LAYER_NAMES:
            return context, part
    return context, "context_root"


def _resolve_relative_module(
    current_module: str,
    is_package: bool,
    level: int,
    node_module: str | None,
) -> str | None:
    """Resolve a relative ImportFrom statement to an absolute dotted module path."""

    # Strip leaf module name when resolving relative imports from non-package files
    parts = current_module.split(".")
    if not is_package:
        parts = parts[:-1]
    trim = level - 1
    if trim > len(parts):
        return None
    if trim > 0:
        parts = parts[:-trim]
    if node_module:
        parts.extend(node_module.split("."))
    return ".".join(parts) if parts else None


def _extract_imports(
    tree: ast.Module,
    module_name: str,
    is_package: bool,
    root_pkg: str,
) -> tuple[tuple[str, ...], tuple[str, ...], dict[str, str]]:
    """Extract sorted internal imports, external roots, and local alias origins.

    Args:
        tree: Parsed `ast.Module` node.
        module_name: Dotted import path of the module being analyzed.
        is_package: True when the source file is an `__init__.py` package module.
        root_pkg: Top-level package name dividing internal from external imports.

    Returns:
        Tuple `(internal_imports, external_imports, symbol_origin_map)` where
        `symbol_origin_map` maps bound local aliases to resolved symbol names.
    """

    # Walk AST to separate internal vs external imports and build local alias map
    internal: set[str] = set()
    external: set[str] = set()
    symbol_map: dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                asname = alias.asname or name.split(".")[0]
                symbol_map[asname] = name
                if name == root_pkg or name.startswith(f"{root_pkg}."):
                    internal.add(name)
                else:
                    external.add(name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            resolved: str | None
            if node.level > 0:
                resolved = _resolve_relative_module(
                    module_name, is_package, node.level, node.module
                )
            else:
                resolved = node.module
            if not resolved:
                continue
            is_internal = resolved == root_pkg or resolved.startswith(f"{root_pkg}.")
            if is_internal:
                internal.add(resolved)
            else:
                external.add(resolved.split(".")[0])
            for alias in node.names:
                if alias.name == "*":
                    continue
                asname = alias.asname or alias.name
                symbol_map[asname] = alias.name if is_internal else f"{resolved}.{alias.name}"

    return tuple(sorted(internal)), tuple(sorted(external)), symbol_map


def _cyclomatic_complexity(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Compute McCabe-style cyclomatic complexity for a function or method AST node.

    Args:
        node: Parsed function or coroutine AST node.

    Returns:
        Integer complexity score (`>= 1`) summing baseline path, control-flow
        branches, boolean operator operands, and comprehension filter clauses.
    """

    # Count baseline path plus each control-flow branch, boolean operator, and filter
    score = 1
    for child in ast.walk(node):
        if isinstance(
            child,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.ExceptHandler,
                ast.IfExp,
                ast.With,
                ast.AsyncWith,
                ast.match_case,
            ),
        ):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(0, len(child.values) - 1)
        elif isinstance(child, ast.comprehension):
            score += len(child.ifs)
    return score


def _extract_calls_and_raises(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    owner_class: str | None,
    symbol_map: dict[str, str],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Extract sorted unique internal call targets and raised exception descriptors.

    Args:
        node: Parsed function or method AST node.
        owner_class: Enclosing class name for `self`/`cls` resolution, or None.
        symbol_map: Mapping of local imported aliases to resolved symbol names.

    Returns:
        Tuple `(calls, raises)` of sorted unique descriptor strings.
    """

    # Collect resolved call targets and normalized raised exception descriptors
    calls: set[str] = set()
    raises: set[str] = set()

    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            func = child.func
            if isinstance(func, ast.Name):
                resolved = symbol_map.get(func.id, func.id)
                calls.add(resolved)
            elif isinstance(func, ast.Attribute):
                if isinstance(func.value, ast.Name) and func.value.id in {"self", "cls"}:
                    if owner_class:
                        calls.add(f"{owner_class}.{func.attr}")
                    else:
                        calls.add(func.attr)
                elif isinstance(func.value, ast.Name):
                    calls.add(f"{func.value.id}.{func.attr}")
                else:
                    calls.add(func.attr)
        elif isinstance(child, ast.Raise) and child.exc is not None:
            exc = child.exc
            if isinstance(exc, ast.Call):
                exc_name = ast.unparse(exc.func)
                if exc.args:
                    msg = ast.unparse(exc.args[0])
                    if len(msg) > 54:
                        msg = msg[:51] + "..."
                    raises.add(f"{exc_name}({msg})")
                else:
                    raises.add(exc_name)
            else:
                raises.add(ast.unparse(exc))

    return tuple(sorted(calls)), tuple(sorted(raises))


def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, str]:
    """Return (full_signature, return_annotation)."""

    # Format function signature including optional PEP 695 type parameters and return hint
    prefix = "async def " if isinstance(node, ast.AsyncFunctionDef) else "def "
    tparams = ""
    if node.type_params:
        tparams = "[" + ", ".join(ast.unparse(tp) for tp in node.type_params) + "]"
    args = ast.unparse(node.args)
    returns = ast.unparse(node.returns) if node.returns else ""
    ret_suffix = f" -> {returns}" if returns else ""
    return f"{prefix}{node.name}{tparams}({args}){ret_suffix}", returns


def _extract_function(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    owner_class: str | None,
    comments_by_line: dict[int, str],
    symbol_map: dict[str, str],
) -> FunctionInfo:
    """Build a complete `FunctionInfo` record for a module function or class method.

    Args:
        node: Parsed function or coroutine AST node.
        owner_class: Enclosing class name for methods, or None for module functions.
        comments_by_line: Mapping of 1-based line numbers to inline comment text.
        symbol_map: Mapping of local imported aliases to resolved symbol names.

    Returns:
        Immutable `FunctionInfo` including signature, docstring, calls, raises,
        body comments, McCabe complexity, and AST fingerprint.
    """

    # Assemble signature, docstring, calls, raises, comments, and complexity fingerprint
    qualified = f"{owner_class}.{node.name}" if owner_class else node.name
    decorators = tuple(f"@{ast.unparse(d)}" for d in node.decorator_list)
    signature, returns = _format_signature(node)
    doc = parse_docstring(ast.get_docstring(node))
    calls, raises = _extract_calls_and_raises(node, owner_class, symbol_map)
    end_lineno = node.end_lineno or node.lineno
    body_comments = tuple(
        comments_by_line[ln] for ln in sorted(comments_by_line) if node.lineno <= ln <= end_lineno
    )
    return FunctionInfo(
        name=node.name,
        qualified_name=qualified,
        is_async=isinstance(node, ast.AsyncFunctionDef),
        decorators=decorators,
        signature=signature,
        returns=returns,
        lineno=node.lineno,
        end_lineno=end_lineno,
        doc=doc,
        calls=calls,
        raises=raises,
        comments=body_comments,
        complexity=_cyclomatic_complexity(node),
        ast_fingerprint=ast.unparse(node),
    )


def _classify_class_kind(bases: tuple[str, ...], decorators: tuple[str, ...]) -> str:
    """Classify a class definition into a semantic stereotype."""

    # Match dataclass decorator first, then inspect base class heads for stereotypes
    if any("dataclass" in d for d in decorators):
        return "dataclass"
    base_heads = {b.split("[", 1)[0].split(".")[-1] for b in bases}
    if base_heads & _ENUM_BASES:
        return "enum"
    if base_heads & _SETTINGS_BASES:
        return "settings"
    if base_heads & _PROTOCOL_BASES:
        return "protocol"
    if base_heads & _EXCEPTION_BASES:
        return "exception"
    return "class"


def _extract_exports(tree: ast.Module) -> tuple[str, ...]:
    """Extract literal string names declared in __all__ if present."""

    # Scan top-level assignments for literal list/tuple __all__ declarations
    for node in tree.body:
        target_name: str | None = None
        value: ast.expr | None = None
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            if isinstance(node.targets[0], ast.Name) and node.targets[0].id == "__all__":
                target_name = "__all__"
                value = node.value
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "__all__"
        ):
            target_name = "__all__"
            value = node.value
        if target_name and isinstance(value, (ast.List, ast.Tuple)):
            names = [
                elt.value
                for elt in value.elts
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            ]
            return tuple(names)
    return ()


def _preview_value(value: ast.expr | None, limit: int = 80) -> str:
    """Unparse an AST expression into a compact preview string."""
    if value is None:
        return ""
    text = ast.unparse(value)
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _extract_class(
    node: ast.ClassDef,
    comments_by_line: dict[int, str],
    symbol_map: dict[str, str],
) -> ClassInfo:
    """Build a `ClassInfo` record from a parsed class AST node.

    Compositions are left empty until `_attach_compositions` runs across the full
    repository snapshot.

    Args:
        node: Parsed `ast.ClassDef` node.
        comments_by_line: Mapping of 1-based line numbers to inline comment text.
        symbol_map: Mapping of local imported aliases to resolved symbol names.

    Returns:
        Immutable `ClassInfo` capturing stereotype, bases, fields, enum members,
        methods, and structural AST fingerprint.
    """

    # Extract bases, decorators, semantic kind, and PEP 695 generic parameters
    bases = tuple(ast.unparse(b) for b in node.bases)
    decorators = tuple(f"@{ast.unparse(d)}" for d in node.decorator_list)
    kind = _classify_class_kind(bases, decorators)
    type_params = (
        "[" + ", ".join(ast.unparse(tp) for tp in node.type_params) + "]"
        if node.type_params
        else ""
    )
    doc = parse_docstring(ast.get_docstring(node))
    fields: list[FieldInfo] = []
    enum_members: list[tuple[str, str]] = []
    methods: list[FunctionInfo] = []

    # Collect annotated fields, enum members, and methods from class body
    for item in node.body:
        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            fname = item.target.id
            fields.append(
                FieldInfo(
                    name=fname,
                    annotation=ast.unparse(item.annotation),
                    default=_preview_value(item.value) if item.value is not None else None,
                    doc=doc.attributes.get(fname, ""),
                    lineno=item.lineno,
                )
            )
        elif isinstance(item, ast.Assign) and kind == "enum":
            for target in item.targets:
                if isinstance(target, ast.Name):
                    enum_members.append((target.id, _preview_value(item.value)))
        elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.append(_extract_function(item, node.name, comments_by_line, symbol_map))

    return ClassInfo(
        name=node.name,
        kind=kind,
        type_params=type_params,
        bases=bases,
        decorators=decorators,
        lineno=node.lineno,
        end_lineno=node.end_lineno or node.lineno,
        doc=doc,
        fields=tuple(fields),
        enum_members=tuple(enum_members),
        methods=tuple(methods),
        compositions=(),
        ast_fingerprint=ast.unparse(node),
    )


def extract_module_snapshot(
    source: str,
    repo_path: str,
    src_root: Path,
    root_pkg: str,
) -> ModuleSnapshot:
    """Parse a single Python source module into a complete `ModuleSnapshot`.

    Args:
        source: UTF-8 Python source text.
        repo_path: Repository-relative POSIX file path under `src_root`.
        src_root: Root directory of the target Python package.
        root_pkg: Top-level package name used to classify contexts and imports.

    Returns:
        Immutable `ModuleSnapshot` containing architectural metadata, imports,
        exports, constants, type aliases, classes, and functions.

    Raises:
        SyntaxError: If `source` is not valid Python syntax.
    """

    # Parse module AST and derive classification, imports, comments, and public exports
    tree = ast.parse(source)
    module_name = _path_to_module(repo_path, src_root)
    is_package = Path(repo_path).name == "__init__.py"
    context, layer = _classify_context_and_layer(module_name, root_pkg)
    internal_imports, external_imports, symbol_map = _extract_imports(
        tree, module_name, is_package, root_pkg
    )
    comments_by_line = _extract_comments_by_line(source)
    mod_doc = parse_docstring(ast.get_docstring(tree)).summary
    exports = _extract_exports(tree)

    # Collect top-level classes, functions, type aliases, and uppercase/private constants
    constants: list[ConstantInfo] = []
    type_aliases: list[TypeAliasInfo] = []
    classes: list[ClassInfo] = []
    functions: list[FunctionInfo] = []

    # Scan top-level AST nodes to extract classes, functions, aliases, and constants
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            classes.append(_extract_class(node, comments_by_line, symbol_map))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(_extract_function(node, None, comments_by_line, symbol_map))
        elif isinstance(node, ast.TypeAlias):
            type_aliases.append(
                TypeAliasInfo(
                    name=node.name.id,
                    value=ast.unparse(node.value),
                    lineno=node.lineno,
                )
            )
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id != "__all__"
                    and (target.id.isupper() or target.id.startswith("_"))
                ):
                    constants.append(
                        ConstantInfo(
                            name=target.id,
                            annotation="",
                            value_preview=_preview_value(node.value),
                            lineno=node.lineno,
                        )
                    )
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            cname = node.target.id
            if cname != "__all__" and (cname.isupper() or cname.startswith("_")):
                constants.append(
                    ConstantInfo(
                        name=cname,
                        annotation=ast.unparse(node.annotation),
                        value_preview=_preview_value(node.value),
                        lineno=node.lineno,
                    )
                )

    return ModuleSnapshot(
        repo_path=repo_path,
        module_name=module_name,
        context=context,
        layer=layer,
        loc=len(source.splitlines()),
        doc=mod_doc,
        exports=exports,
        internal_imports=internal_imports,
        external_imports=external_imports,
        constants=tuple(constants),
        type_aliases=tuple(type_aliases),
        classes=tuple(classes),
        functions=tuple(functions),
    )


def extract_test_module(source: str, repo_path: str, root_pkg: str) -> TestModuleInfo:
    """Count `test_*` callables and collect imported production modules for a test file.

    Args:
        source: UTF-8 Python test source text.
        repo_path: Repository-relative POSIX path to the test file.
        root_pkg: Top-level production package name to trace imports against.

    Returns:
        Immutable `TestModuleInfo` with sorted test names and imported modules.

    Raises:
        SyntaxError: If `source` is not valid Python syntax.
    """

    # Collect top-level test_* functions and Test* class methods
    tree = ast.parse(source)
    test_names: list[str] = []
    imported: set[str] = set()

    # Scan top-level definitions for test_* functions and Test* classes
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith(
            "test_"
        ):
            test_names.append(node.name)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for item in node.body:
                if isinstance(
                    item, (ast.FunctionDef, ast.AsyncFunctionDef)
                ) and item.name.startswith("test_"):
                    test_names.append(f"{node.name}.{item.name}")

    # Record internal package imports to map test files back to production modules
    for walk_node in ast.walk(tree):
        if isinstance(walk_node, ast.Import):
            for alias in walk_node.names:
                if alias.name == root_pkg or alias.name.startswith(f"{root_pkg}."):
                    imported.add(alias.name)
        elif (
            isinstance(walk_node, ast.ImportFrom)
            and walk_node.module
            and (walk_node.module == root_pkg or walk_node.module.startswith(f"{root_pkg}."))
        ):
            imported.add(walk_node.module)

    return TestModuleInfo(
        repo_path=repo_path,
        test_count=len(test_names),
        test_names=tuple(sorted(test_names)),
        imported_modules=tuple(sorted(imported)),
    )


def _attach_compositions(modules: dict[str, ModuleSnapshot]) -> dict[str, ModuleSnapshot]:
    """Resolve field-annotation compositions against all known classes in a snapshot.

    Scans every class field annotation for capitalized type identifiers matching
    other known classes in the repository snapshot, deduplicating pairs per class.

    Args:
        modules: Mapping of dotted module names to extracted `ModuleSnapshot` objects.

    Returns:
        New module dictionary with each `ClassInfo.compositions` populated.
    """

    # Build global class-name index so cross-module field compositions resolve cleanly
    known_classes = {cls.name for mod in modules.values() for cls in mod.classes}
    updated: dict[str, ModuleSnapshot] = {}

    for mod_name, mod in modules.items():
        new_classes: list[ClassInfo] = []
        for cls in mod.classes:
            comps: list[tuple[str, str]] = []
            seen: set[tuple[str, str]] = set()
            for field in cls.fields:
                for token in _TYPE_NAME_RE.findall(field.annotation):
                    if token in known_classes and token != cls.name:
                        pair = (field.name, token)
                        if pair not in seen:
                            seen.add(pair)
                            comps.append(pair)
            new_classes.append(
                ClassInfo(
                    name=cls.name,
                    kind=cls.kind,
                    type_params=cls.type_params,
                    bases=cls.bases,
                    decorators=cls.decorators,
                    lineno=cls.lineno,
                    end_lineno=cls.end_lineno,
                    doc=cls.doc,
                    fields=cls.fields,
                    enum_members=cls.enum_members,
                    methods=cls.methods,
                    compositions=tuple(comps),
                    ast_fingerprint=cls.ast_fingerprint,
                )
            )
        updated[mod_name] = ModuleSnapshot(
            repo_path=mod.repo_path,
            module_name=mod.module_name,
            context=mod.context,
            layer=mod.layer,
            loc=mod.loc,
            doc=mod.doc,
            exports=mod.exports,
            internal_imports=mod.internal_imports,
            external_imports=mod.external_imports,
            constants=mod.constants,
            type_aliases=mod.type_aliases,
            classes=tuple(new_classes),
            functions=mod.functions,
        )
    return updated


def build_repo_snapshot(
    rev: str,
    src_root: Path,
    tests_root: Path,
    root_pkg: str,
) -> RepoSnapshot:
    """Build a complete `RepoSnapshot` at a Git revision or live `WORKTREE`.

    Skips unreadable files or files failing Python syntax parsing without aborting
    the snapshot build, then attaches cross-module class compositions and indexes
    ADR and SPEC markdown files.

    Args:
        rev: Git commit/ref or `"WORKTREE"`.
        src_root: Repo-relative path to production Python sources.
        tests_root: Repo-relative path to test suites.
        root_pkg: Top-level Python package name.

    Returns:
        Immutable `RepoSnapshot` ready for diffing and diagram generation.
    """

    # Parse all Python source modules under src_root, skipping unreadable or invalid syntax
    modules: dict[str, ModuleSnapshot] = {}
    for repo_path in list_tree_files(rev, src_root.as_posix()):
        if not repo_path.endswith(".py"):
            continue
        source = read_file_at_rev(rev, repo_path)
        if source is None:
            continue
        try:
            snap = extract_module_snapshot(source, repo_path, src_root, root_pkg)
        except SyntaxError:
            continue
        modules[snap.module_name] = snap

    # Link inter-class compositions after all modules in the snapshot are parsed
    modules = _attach_compositions(modules)

    # Parse all test modules under tests_root for symbol-to-test traceability
    tests: list[TestModuleInfo] = []
    for repo_path in list_tree_files(rev, tests_root.as_posix()):
        if not repo_path.endswith(".py"):
            continue
        source = read_file_at_rev(rev, repo_path)
        if source is None:
            continue
        try:
            tests.append(extract_test_module(source, repo_path, root_pkg))
        except SyntaxError:
            continue

    # Index ADR and SPEC markdown files for strategic overview traceability
    adr_files = tuple(
        p
        for p in list_tree_files(rev, "docs/adr")
        if p.endswith(".md") and not p.endswith("README.md")
    )
    spec_files = tuple(
        p for p in list_tree_files(rev, "docs/specs") if p.endswith(".md") and "SPEC-" in p
    )

    return RepoSnapshot(
        rev=rev,
        modules=modules,
        tests=tuple(tests),
        adr_files=adr_files,
        spec_files=spec_files,
    )
