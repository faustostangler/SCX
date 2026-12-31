"""Tests for the self-contained offline HTML cockpit builder."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from code_atlas.html_builder import WEB_ASSETS_DIR, build_atlas_html


def _sample_payload(*, subject: str = "feat: add atlas") -> dict[str, Any]:
    """Build a minimal valid schema v1.0 payload for builder tests."""
    return {
        "schema_version": "1.0",
        "repo_name": "SCX",
        "repo_root": "/workspace/SCX",
        "generated_at": "2026-12-31T14:00:00Z",
        "head_sha": "abc1234",
        "commits": [
            {
                "index": 0,
                "sha": "abc1234def5678",
                "short_sha": "abc1234",
                "parent": None,
                "iso_date": "2026-12-31T12:00:00Z",
                "file_ts": "2026-12-31_12-00-00",
                "author": "Dev",
                "subject": subject,
                "body": "",
                "category": "feat",
                "refs": ["ADR-0001"],
                "changed_files": [{"status": "A", "path": "src/scx/core.py"}],
                "metrics": {
                    "total_modules": 1,
                    "populated_modules": 1,
                    "total_loc": 20,
                    "total_classes": 1,
                    "total_methods": 1,
                    "total_functions": 0,
                    "total_type_aliases": 0,
                    "total_symbols": 2,
                    "total_tests": 1,
                    "added": 2,
                    "modified": 0,
                    "removed": 0,
                },
                "deltas": [],
                "adrs": ["ADR-0001"],
                "specs": [],
                "contexts": [
                    {
                        "id": "shared_kernel",
                        "name": "shared_kernel",
                        "zone": "kernel",
                        "files": 1,
                        "populated_files": 1,
                        "loc": 20,
                        "classes": 1,
                        "methods": 1,
                        "functions": 0,
                        "type_aliases": 0,
                        "complexity_sum": 2,
                        "churn": 1,
                        "test_count": 1,
                        "refs": ["ADR-0001"],
                    }
                ],
                "modules": [
                    {
                        "id": "scx.core",
                        "module_name": "scx.core",
                        "short_name": "core",
                        "repo_path": "src/scx/core.py",
                        "context": "shared_kernel",
                        "layer": "kernel",
                        "zone": "kernel",
                        "is_populated": True,
                        "loc": 20,
                        "doc": "Core module.",
                        "exports": ["ContentHash"],
                        "internal_imports": [],
                        "external_imports": [],
                        "constants": [],
                        "type_aliases": [],
                        "churn": 1,
                        "complexity_max": 2,
                        "complexity_sum": 2,
                        "docstring_coverage": 1.0,
                        "mapped_tests": [{"path": "tests/test_core.py", "count": 1}],
                        "refs": ["ADR-0001"],
                        "classes": [
                            {
                                "id": "scx.core::class::ContentHash",
                                "name": "ContentHash",
                                "kind": "dataclass",
                                "type_params": [],
                                "bases": [],
                                "decorators": ["dataclass"],
                                "lineno": 4,
                                "end_lineno": 15,
                                "doc_summary": "Hash value object.",
                                "doc_attributes": {},
                                "fields": [
                                    {
                                        "name": "value",
                                        "annotation": "str",
                                        "default": None,
                                        "doc": "",
                                        "lineno": 6,
                                    }
                                ],
                                "enum_members": [],
                                "compositions": [],
                                "churn": 1,
                                "methods": [
                                    {
                                        "id": "scx.core::method::ContentHash.digest",
                                        "name": "digest",
                                        "qualified_name": "ContentHash.digest",
                                        "is_async": False,
                                        "decorators": [],
                                        "signature": "(self) -> str",
                                        "returns": "str",
                                        "lineno": 10,
                                        "end_lineno": 14,
                                        "doc_summary": "Return digest.",
                                        "doc_args": {},
                                        "doc_returns": "Digest string.",
                                        "doc_raises": {},
                                        "calls": [],
                                        "raises": [],
                                        "comments": [],
                                        "complexity": 1,
                                        "snippet": (
                                            "def digest(self) -> str:\n    return self.value"
                                        ),
                                    }
                                ],
                            }
                        ],
                        "functions": [],
                    }
                ],
                "edges": {
                    "context_deps": [],
                    "module_deps": [],
                    "class_relations": [],
                    "call_edges": [],
                    "raise_edges": [],
                },
            }
        ],
        "lineage": {},
    }


def _extract_embedded_json(html_text: str) -> dict[str, Any]:
    """Extract and decode the embedded JSON payload from generated HTML."""
    match = re.search(
        r'<script id="atlas-data" type="application/json">(.*?)</script>',
        html_text,
        flags=re.DOTALL,
    )
    assert match is not None, "atlas-data script tag missing"
    unescaped = match.group(1).replace("<\\/", "</").replace("<\\!--", "<!--")
    parsed: dict[str, Any] = json.loads(unescaped)
    return parsed


def test_build_atlas_html_creates_single_self_contained_file(tmp_path: Path) -> None:
    """Output file is created with parent directories and contains inlined assets."""
    out_path = tmp_path / "nested" / "diagrams" / "atlas.html"
    payload = _sample_payload()

    returned = build_atlas_html(payload, out_path)

    assert returned == out_path
    assert out_path.is_file()
    content = out_path.read_text(encoding="utf-8")
    assert "/*__ATLAS_CSS__*/" not in content
    assert "/*__ATLAS_VENDOR_JS__*/" not in content
    assert "/*__ATLAS_JS__*/" not in content
    assert "__ATLAS_DATA_JSON__" not in content
    assert "__ATLAS_TITLE__" not in content
    assert "--bg-canvas: #f8fafc;" in content
    assert "/* vendor: cytoscape/dist/cytoscape.min.js */" in content
    assert "/* vendor: elkjs/lib/elk.bundled.js */" in content
    assert "/* vendor: cytoscape-elk/dist/cytoscape-elk.js */" in content
    assert "/* vendor: d3/dist/d3.min.js */" in content
    assert 'closedby="any"' in content
    assert 'role="tablist"' in content
    assert 'type="range"' in content
    assert _extract_embedded_json(content)["repo_name"] == "SCX"


def test_build_atlas_html_escapes_script_breakout_and_separators(tmp_path: Path) -> None:
    """Closing script tags, HTML comments, and JS line separators are escaped."""
    out_path = tmp_path / "atlas.html"
    evil = "</script><script>alert(1)</script><!--\u2028\u2029"
    payload = _sample_payload(subject=evil)

    build_atlas_html(payload, out_path)
    content = out_path.read_text(encoding="utf-8")

    data_start = content.index('<script id="atlas-data" type="application/json">')
    script_close = content.index("</script>", data_start)
    embedded = content[data_start:script_close]

    assert "<\\/script>" in embedded
    assert "<\\!--" in embedded
    assert "\u2028" not in embedded
    assert "\u2029" not in embedded
    assert "\\u2028" in embedded
    assert "\\u2029" in embedded
    assert _extract_embedded_json(content)["commits"][0]["subject"] == evil


def test_build_atlas_html_has_zero_external_cdn_dependencies(tmp_path: Path) -> None:
    """Generated HTML contains no external HTTP/HTTPS script, link, or CSS imports."""
    out_path = tmp_path / "atlas.html"
    build_atlas_html(_sample_payload(), out_path)
    content = out_path.read_text(encoding="utf-8")

    assert not re.search(r"<script[^>]+src=['\"]https?://", content, flags=re.IGNORECASE)
    assert not re.search(r"<link[^>]+href=['\"]https?://", content, flags=re.IGNORECASE)
    assert not re.search(r"@import\s+url\(['\"]?https?://", content, flags=re.IGNORECASE)
    assert not re.search(r"url\(['\"]?https?://", content, flags=re.IGNORECASE)
    assert WEB_ASSETS_DIR.is_dir()


def test_build_atlas_html_contains_all_required_axes_and_projections(tmp_path: Path) -> None:
    """All 5 projection tabs, lens selector, diff toggle, search dialog, and exports exist."""
    out_path = tmp_path / "atlas.html"
    build_atlas_html(_sample_payload(), out_path)
    content = out_path.read_text(encoding="utf-8")

    for label in (
        "Blueprint Graph",
        "Treemap",
        "DSM Matrix",
        "Forest-to-Leaf Tree",
        "Analytics &amp; Lineage",
        "Diff A ↔ B",
        "Export SVG",
        "Export PNG (2x)",
        "Hotspots (Churn \u00d7 CC)",
        "Quality (Tests &amp; Docs)",
        "ADR / SPEC",
        "Leaf Inspector",
        "Blast Radius",
    ):
        assert label in content, f"Missing UI element: {label}"
