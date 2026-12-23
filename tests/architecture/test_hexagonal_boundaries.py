"""Architectural fitness functions enforcing Hexagonal and import hygiene rules."""

from __future__ import annotations

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "scx"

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


def test_no_src_prefix_imports_inside_src() -> None:
    """Enforce import hygiene: never use `src.` prefixes inside `src/scx`."""
    violations: list[str] = []
    for py_file in _iter_python_files(SRC_ROOT):
        for module_name in _extract_imports(py_file):
            if module_name == "src" or module_name.startswith("src."):
                rel = py_file.relative_to(SRC_ROOT.parent.parent)
                violations.append(f"{rel}: forbidden import '{module_name}'")
    assert not violations, "Import hygiene violations:\n" + "\n".join(violations)


def test_domain_has_zero_framework_or_outer_layer_imports() -> None:
    """Enforce Hexagonal core purity: `scx.domain` never imports outer layers or I/O frameworks."""
    domain_dir = SRC_ROOT / "domain"
    forbidden_internal = (
        "scx.application",
        "scx.infrastructure",
        "scx.presentation",
        "scx.config",
    )
    violations: list[str] = []
    for py_file in _iter_python_files(domain_dir):
        for module_name in _extract_imports(py_file):
            root_pkg = module_name.split(".", maxsplit=1)[0]
            if root_pkg in FORBIDDEN_DOMAIN_ROOTS or module_name.startswith(forbidden_internal):
                rel = py_file.relative_to(SRC_ROOT.parent.parent)
                violations.append(f"{rel}: forbidden domain import '{module_name}'")
    assert not violations, "Domain purity violations:\n" + "\n".join(violations)


def test_application_does_not_import_infrastructure_or_presentation() -> None:
    """Enforce Dependency Inversion: `scx.application` depends only on `scx.domain` and stdlib."""
    app_dir = SRC_ROOT / "application"
    forbidden_internal = ("scx.infrastructure", "scx.presentation", "scx.config")
    violations: list[str] = []
    for py_file in _iter_python_files(app_dir):
        for module_name in _extract_imports(py_file):
            if module_name.startswith(forbidden_internal):
                rel = py_file.relative_to(SRC_ROOT.parent.parent)
                violations.append(f"{rel}: forbidden application import '{module_name}'")
    assert not violations, "Application boundary violations:\n" + "\n".join(violations)
