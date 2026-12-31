"""Immutable data models for the SCX Code Atlas AST, Git, and rendering pipeline.

Defines frozen slotted dataclasses representing parsed docstrings, Python AST
symbols, repository snapshots, Git commit metadata, structural deltas, and
Mermaid render jobs. Exposes all model classes plus the `EMPTY_DOC` sentinel.
Depends only on Python standard library modules with no import side effects.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True, slots=True)
class DocInfo:
    """Parsed Google-style docstring components for a class or callable.

    Frozen slotted value object holding extracted summary and structured section
    mappings.

    Attributes:
        summary: First non-empty summary line from the docstring.
        args: Mapping of argument name to description from `Args:`.
        attributes: Mapping of attribute name to description from `Attributes:`.
        returns: Concatenated return description from `Returns:`.
        raises: Mapping of exception type to description from `Raises:`.
    """

    summary: str
    args: dict[str, str]
    attributes: dict[str, str]
    returns: str
    raises: dict[str, str]


EMPTY_DOC = DocInfo(summary="", args={}, attributes={}, returns="", raises={})


@dataclass(frozen=True, slots=True)
class FieldInfo:
    """Annotated class field metadata extracted from a class body.

    Frozen slotted value object.

    Attributes:
        name: Field identifier.
        annotation: Unparsed type annotation expression.
        default: Compact preview of the default value, or None if required.
        doc: Field description extracted from the owning class `Attributes:` block.
        lineno: 1-based starting line number in the source file.
    """

    name: str
    annotation: str
    default: str | None
    doc: str
    lineno: int


@dataclass(frozen=True, slots=True)
class FunctionInfo:
    """Extracted function or method metadata including behavior and complexity.

    Frozen slotted value object capturing signature, docstring, internal calls,
    raised exceptions, inline comments, McCabe complexity, and AST fingerprint.

    Attributes:
        name: Unqualified function or method name.
        qualified_name: `Class.method` for methods, or `name` for module functions.
        is_async: True when defined with `async def`.
        decorators: Formatted decorator strings prefixed with `@`.
        signature: Full unparsed `def`/`async def` signature string.
        returns: Unparsed return type annotation, or empty string if absent.
        lineno: 1-based starting line number.
        end_lineno: 1-based ending line number.
        doc: Parsed `DocInfo` extracted from the callable docstring.
        calls: Sorted unique resolved call target names.
        raises: Sorted unique raised exception descriptors.
        comments: Inline step comments found within `[lineno, end_lineno]`.
        complexity: McCabe-style cyclomatic complexity (`>= 1`).
        ast_fingerprint: Canonical `ast.unparse` string for structural diffing.
    """

    name: str
    qualified_name: str
    is_async: bool
    decorators: tuple[str, ...]
    signature: str
    returns: str
    lineno: int
    end_lineno: int
    doc: DocInfo
    calls: tuple[str, ...]
    raises: tuple[str, ...]
    comments: tuple[str, ...]
    complexity: int
    ast_fingerprint: str


@dataclass(frozen=True, slots=True)
class ClassInfo:
    """Extracted class, dataclass, enum, protocol, or settings metadata.

    Frozen slotted value object carrying semantic stereotype, members, resolved
    field compositions, and structural AST fingerprint.

    Attributes:
        name: Class identifier.
        kind: Semantic stereotype (`dataclass`, `enum`, `settings`, `protocol`,
            `exception`, or `class`).
        type_params: Formatted PEP 695 generic type parameter list, or empty string.
        bases: Unparsed base class expressions.
        decorators: Formatted decorator strings prefixed with `@`.
        lineno: 1-based starting line number.
        end_lineno: 1-based ending line number.
        doc: Parsed `DocInfo` extracted from the class docstring.
        fields: Annotated class fields in declaration order.
        enum_members: `(name, value_preview)` pairs when `kind == "enum"`.
        methods: Extracted methods in declaration order.
        compositions: `(field_name, target_class)` pairs resolved across modules.
        ast_fingerprint: Canonical `ast.unparse` string for structural diffing.
    """

    name: str
    kind: str
    type_params: str
    bases: tuple[str, ...]
    decorators: tuple[str, ...]
    lineno: int
    end_lineno: int
    doc: DocInfo
    fields: tuple[FieldInfo, ...]
    enum_members: tuple[tuple[str, str], ...]
    methods: tuple[FunctionInfo, ...]
    compositions: tuple[tuple[str, str], ...]
    ast_fingerprint: str


@dataclass(frozen=True, slots=True)
class TypeAliasInfo:
    """Python 3.12 PEP 695 `type` alias metadata.

    Frozen slotted value object.

    Attributes:
        name: Alias identifier.
        value: Unparsed right-hand type expression.
        lineno: 1-based source line number.
    """

    name: str
    value: str
    lineno: int


@dataclass(frozen=True, slots=True)
class ConstantInfo:
    """Module-level uppercase or private constant metadata.

    Frozen slotted value object.

    Attributes:
        name: Constant identifier.
        annotation: Unparsed type annotation, or empty string if unannotated.
        value_preview: Truncated `ast.unparse` preview of the assigned value.
        lineno: 1-based source line number.
    """

    name: str
    annotation: str
    value_preview: str
    lineno: int


@dataclass(frozen=True, slots=True)
class ModuleSnapshot:
    """Complete AST snapshot for a single Python source module.

    Frozen slotted value object summarizing architectural classification, imports,
    exports, and extracted symbols for one module at a specific revision.

    Attributes:
        repo_path: Repository-relative POSIX path to the `.py` file.
        module_name: Dotted Python import path (without trailing `.__init__`).
        context: Classified Bounded Context or top-level namespace.
        layer: Classified Hexagonal layer or special role (`shared_kernel`, `exporter`, etc.).
        loc: Total line count of the module source.
        doc: Module docstring summary line.
        exports: Literal names declared in `__all__`.
        internal_imports: Sorted dotted imports within the root package.
        external_imports: Sorted root names of external imports.
        constants: Extracted module-level constants.
        type_aliases: Extracted PEP 695 type aliases.
        classes: Extracted classes with resolved compositions.
        functions: Extracted top-level functions.
    """

    repo_path: str
    module_name: str
    context: str
    layer: str
    loc: int
    doc: str
    exports: tuple[str, ...]
    internal_imports: tuple[str, ...]
    external_imports: tuple[str, ...]
    constants: tuple[ConstantInfo, ...]
    type_aliases: tuple[TypeAliasInfo, ...]
    classes: tuple[ClassInfo, ...]
    functions: tuple[FunctionInfo, ...]

    @property
    def is_populated(self) -> bool:
        """Return True when module defines at least one class, function, or type alias."""
        return bool(self.classes or self.functions or self.type_aliases)


@dataclass(frozen=True, slots=True)
class TestModuleInfo:
    """Discovered test counts and imported production modules for one test file.

    Frozen slotted value object enabling symbol-to-test traceability.

    Attributes:
        repo_path: Repository-relative POSIX path to the test file.
        test_count: Number of discovered `test_*` functions and methods.
        test_names: Sorted names of discovered test callables.
        imported_modules: Sorted production modules imported from the root package.
    """

    repo_path: str
    test_count: int
    test_names: tuple[str, ...]
    imported_modules: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class RepoSnapshot:
    """Full repository snapshot at a Git revision or live working tree.

    Frozen slotted value object indexing parsed source modules, tests, ADRs, and Specs.

    Attributes:
        rev: Git commit SHA, ref, or `"WORKTREE"` sentinel.
        modules: Mapping of dotted `module_name` to `ModuleSnapshot`.
        tests: Parsed `TestModuleInfo` records discovered under `tests_root`.
        adr_files: Repository-relative paths to ADR markdown files.
        spec_files: Repository-relative paths to SPEC markdown files.
    """

    rev: str
    modules: dict[str, ModuleSnapshot]
    tests: tuple[TestModuleInfo, ...]
    adr_files: tuple[str, ...]
    spec_files: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CommitInfo:
    """Metadata and changed files for a single Git commit.

    Frozen slotted value object hydrated from `git log` and `git diff-tree`.

    Attributes:
        sha: Full 40-character Git commit hash.
        short_sha: Abbreviated Git commit hash.
        parent: First parent commit hash, or None for root commits.
        iso_date: Author date string formatted via Git `%ai`.
        file_ts: Filesystem-safe timestamp (`YYYY-MM-DD HH-MM-SS`).
        author: Commit author name.
        subject: First line of the commit message.
        body: Trimmed commit message body.
        refs: Sorted unique `ADR-NNNN` / `SPEC-NNNN` references found in message.
        changed_files: `(status_letter, repo_path)` pairs modified by the commit.
    """

    sha: str
    short_sha: str
    parent: str | None
    iso_date: str
    file_ts: str
    author: str
    subject: str
    body: str
    refs: tuple[str, ...]
    changed_files: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class SymbolDelta:
    """Single added, modified, or removed symbol between two repository snapshots.

    Frozen slotted value object produced by `diff_engine.diff_snapshots`.

    Attributes:
        change: Transition kind (`added`, `modified`, or `removed`).
        module: Dotted module name containing the symbol.
        kind: Symbol category (`module`, `class`, `method`, `func`, `type`, or `field`).
        symbol: Symbol identifier (qualified as `Class.member` for class members).
        summary: Docstring summary or inferred behavior description.
        detail: Signature, line range, or type transition details.
    """

    change: Literal["added", "modified", "removed"]
    module: str
    kind: Literal["module", "class", "method", "func", "type", "field"]
    symbol: str
    summary: str
    detail: str


@dataclass(frozen=True, slots=True)
class RenderJob:
    """Single Mermaid diagram rendering job queued for headless Chrome batching.

    Frozen slotted value object mapping Mermaid markup to requested output paths.

    Attributes:
        diagram_id: Unique job identifier passed to the renderer harness.
        code: Raw Mermaid diagram source text.
        svg_path: Optional output path for vector SVG rendering.
        jpg_path: Optional output path for raster JPEG screenshot rendering.
        png_path: Optional output path for raster PNG screenshot rendering.
        title: Optional editorial header title rendered above the diagram.
        subtitle: Optional editorial subtitle rendered below the title.
    """

    diagram_id: str
    code: str
    svg_path: Path | None
    jpg_path: Path | None
    png_path: Path | None
    title: str = ""
    subtitle: str = ""
