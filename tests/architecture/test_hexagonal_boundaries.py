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
    return sorted(directory.rglob("*.py"))


def _extract_imports(file_path: Path) -> list[str]:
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
    assert not (SRC_ROOT / "editorial").exists(), "Obsolete package 'editorial' must not exist"
    for ctx in BOUNDED_CONTEXTS:
        for layer in ("domain", "application", "infrastructure"):
            layer_init = SRC_ROOT / ctx / layer / "__init__.py"
            assert layer_init.is_file(), f"Missing Hexagonal layer package: {layer_init}"
    for exporter in THIN_EXPORTERS:
        exp_init = SRC_ROOT / exporter / "__init__.py"
        assert exp_init.is_file(), f"Missing thin exporter package: {exp_init}"


def test_no_src_prefix_imports_inside_src() -> None:
    """Enforce import hygiene: never use `src.` prefixes inside `src/scx`."""
    violations: list[str] = []
    for py_file in _iter_python_files(SRC_ROOT):
        for module_name in _extract_imports(py_file):
            if module_name == "src" or module_name.startswith("src."):
                rel = py_file.relative_to(SRC_ROOT.parent.parent)
                violations.append(f"{rel}: forbidden import '{module_name}'")
    assert not violations, "Import hygiene violations:\n" + "\n".join(violations)


def test_context_domain_layers_and_shared_kernel_have_zero_framework_imports() -> None:
    """Enforce Hexagonal core purity inside every Bounded Context and `shared_kernel`."""
    core_dirs = [
        SRC_ROOT / "shared_kernel",
        *(SRC_ROOT / ctx / "domain" for ctx in BOUNDED_CONTEXTS),
    ]
    forbidden_internal = ("scx.presentation", "scx.config")
    violations: list[str] = []
    for core_dir in core_dirs:
        for py_file in _iter_python_files(core_dir):
            for module_name in _extract_imports(py_file):
                root_pkg = module_name.split(".", maxsplit=1)[0]
                if root_pkg in FORBIDDEN_DOMAIN_ROOTS or module_name.startswith(forbidden_internal):
                    rel = py_file.relative_to(SRC_ROOT.parent.parent)
                    violations.append(f"{rel}: forbidden core import '{module_name}'")
    assert not violations, "Domain purity violations:\n" + "\n".join(violations)


def test_context_application_layers_do_not_import_infrastructure_or_presentation() -> None:
    """Enforce Dependency Inversion inside every Bounded Context."""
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
    assert not violations, "Application boundary violations:\n" + "\n".join(violations)
