"""Architectural fitness functions enforcing Hexagonal layers and import hygiene."""

from __future__ import annotations

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "scx"

BOUNDED_CONTEXTS: tuple[str, ...] = (
    "domain_profile",
    "compliance",
    "discovery",
    "ingestion",
    "taxonomy",
    "synthesis",
    "ontology",
    "pedagogy",
    "production",
    "reasoning",
)

THIN_EXPORTERS: tuple[str, ...] = (
    "pes_export",
    "compendium_export",
)

AUTHORIZED_EPISTEMIC_IMPORTERS: frozenset[str] = frozenset(
    {
        "ingestion",
        "synthesis",
        "ontology",
        "reasoning",
    }
)

FORBIDDEN_DOMAIN_ROOTS: frozenset[str] = frozenset(
    {
        "httpx",
        "requests",
        "sqlalchemy",
        "psycopg",
        "asyncpg",
        "redis",
        "typer",
        "fastapi",
        "pydantic_settings",
        "langfuse",
        "opentelemetry",
        "structlog",
        "pyoxigraph",
        "duckdb",
        "polars",
        "pyarrow",
        "rudof",
        "reasonable",
        "z3",
        "ortools",
    }
)


def _iter_python_files(directory: Path) -> list[Path]:
    """Return sorted list of all Python source files recursively under directory."""
    return sorted(directory.rglob("*.py"))


def _extract_imports(file_path: Path) -> list[str]:
    """Extract all imported module names from a Python source file via AST."""

    # Parse module AST and collect absolute import targets from both import forms
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.append(node.module)
    return imports


def test_expected_greenfield_packages_exist_and_no_obsolete_dirs_remain() -> None:
    """Verify exact 10 Bounded Contexts, 2 thin exporters, and zero obsolete packages."""

    # Guard against regression back to removed legacy package
    assert not (SRC_ROOT / "editorial").exists(), "Obsolete package 'editorial' must not exist"

    # Verify all three Hexagonal layer packages exist for every Bounded Context
    for ctx in BOUNDED_CONTEXTS:
        for layer in ("domain", "application", "infrastructure"):
            layer_init = SRC_ROOT / ctx / layer / "__init__.py"
            assert layer_init.is_file(), f"Missing Hexagonal layer package: {layer_init}"

    # Verify thin exporter packages remain present
    for exporter in THIN_EXPORTERS:
        exp_init = SRC_ROOT / exporter / "__init__.py"
        assert exp_init.is_file(), f"Missing thin exporter package: {exp_init}"

    # Verify Published Language contracts package hierarchy
    assert (SRC_ROOT / "contracts" / "__init__.py").is_file(), (
        "Missing namespace package: src/scx/contracts/__init__.py"
    )
    assert (SRC_ROOT / "contracts" / "epistemic" / "__init__.py").is_file(), (
        "Missing Published Language package: src/scx/contracts/epistemic/__init__.py"
    )


def test_no_src_prefix_imports_inside_src() -> None:
    """Enforce import hygiene: never use `src.` prefixes inside `src/scx`."""

    # Collect any module importing via the forbidden `src.` prefix
    violations: list[str] = []
    for py_file in _iter_python_files(SRC_ROOT):
        for module_name in _extract_imports(py_file):
            if module_name == "src" or module_name.startswith("src."):
                rel = py_file.relative_to(SRC_ROOT.parent.parent)
                violations.append(f"{rel}: forbidden import '{module_name}'")

    # Fail with full list of offending files and imports
    assert not violations, "Import hygiene violations:\n" + "\n".join(violations)


def test_context_domain_layers_and_shared_kernel_have_zero_framework_imports() -> None:
    """Enforce Hexagonal core purity inside every Bounded Context and `shared_kernel`."""

    # Assemble all core directories that must stay free of framework and outer-layer imports
    core_dirs = [
        SRC_ROOT / "shared_kernel",
        SRC_ROOT / "contracts" / "epistemic",
        *(SRC_ROOT / ctx / "domain" for ctx in BOUNDED_CONTEXTS),
    ]
    forbidden_internal = ("scx.presentation", "scx.config")

    # Scan every core module for forbidden external roots or outer internal packages
    violations: list[str] = []
    for core_dir in core_dirs:
        for py_file in _iter_python_files(core_dir):
            for module_name in _extract_imports(py_file):
                root_pkg = module_name.split(".", maxsplit=1)[0]
                if root_pkg in FORBIDDEN_DOMAIN_ROOTS or module_name.startswith(forbidden_internal):
                    rel = py_file.relative_to(SRC_ROOT.parent.parent)
                    violations.append(f"{rel}: forbidden core import '{module_name}'")

    # Assert zero purity violations across all cores
    assert not violations, "Domain purity violations:\n" + "\n".join(violations)


def test_context_application_layers_do_not_import_infrastructure_or_presentation() -> None:
    """Enforce Dependency Inversion inside every Bounded Context."""

    # Check every Bounded Context application layer against outer-layer imports
    violations: list[str] = []
    for ctx in BOUNDED_CONTEXTS:
        app_dir = SRC_ROOT / ctx / "application"
        forbidden_internal = (
            f"scx.{ctx}.infrastructure",
            "scx.presentation",
            "scx.config",
        )
        for py_file in _iter_python_files(app_dir):
            for module_name in _extract_imports(py_file):
                if module_name.startswith(forbidden_internal):
                    rel = py_file.relative_to(SRC_ROOT.parent.parent)
                    violations.append(f"{rel}: forbidden application import '{module_name}'")

    # Assert Dependency Inversion holds across all contexts
    assert not violations, "Application boundary violations:\n" + "\n".join(violations)


def _imports_epistemic_contracts(file_path: Path) -> bool:
    """Return True when file_path imports `scx.contracts.epistemic` in any form."""

    # Detect direct, submodule, or `from scx.contracts import epistemic` references
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "scx.contracts.epistemic" or alias.name.startswith(
                    "scx.contracts.epistemic."
                ):
                    return True
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            if node.module == "scx.contracts.epistemic" or node.module.startswith(
                "scx.contracts.epistemic."
            ):
                return True
            if node.module == "scx.contracts" and any(
                alias.name == "epistemic" for alias in node.names
            ):
                return True
    return False


def test_epistemic_contracts_only_imported_by_authorized_contexts() -> None:
    """Restrict `scx.contracts.epistemic` imports strictly to authorized contexts."""

    # Skip authorized consumer contexts and the contracts package itself
    violations: list[str] = []
    for py_file in _iter_python_files(SRC_ROOT):
        rel_to_pkg = py_file.relative_to(SRC_ROOT)
        parts = rel_to_pkg.parts
        if parts[0] in AUTHORIZED_EPISTEMIC_IMPORTERS:
            continue
        if len(parts) >= 2 and parts[0] == "contracts" and parts[1] == "epistemic":
            continue
        if _imports_epistemic_contracts(py_file):
            rel = py_file.relative_to(SRC_ROOT.parent.parent)
            violations.append(f"{rel}: unauthorized import of scx.contracts.epistemic")

    # Assert no unauthorized context accesses epistemic contracts
    assert not violations, "Epistemic contracts access violations:\n" + "\n".join(violations)
