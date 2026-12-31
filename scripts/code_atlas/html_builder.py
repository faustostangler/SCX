"""Self-contained offline HTML assembler for the SCX interactive Code Atlas cockpit.

Loads the template, stylesheet, and client-side JavaScript from ``web_assets/``,
safely serializes the atlas payload JSON with script-tag breakout escaping, and
writes a single offline HTML document with zero external CDN dependencies.

Exports:
    WEB_ASSETS_DIR: Path to the bundled static assets directory.
    build_atlas_html: Assemble and write the self-contained atlas HTML file.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

WEB_ASSETS_DIR: Path = Path(__file__).resolve().parent / "web_assets"
NODE_MODULES_DIR: Path = Path(__file__).resolve().parent / "renderer" / "node_modules"

VENDOR_JS_BUNDLES: tuple[str, ...] = (
    "cytoscape/dist/cytoscape.min.js",
    "elkjs/lib/elk.bundled.js",
    "cytoscape-elk/dist/cytoscape-elk.js",
    "d3/dist/d3.min.js",
)

_CSS_PLACEHOLDER = "/*__ATLAS_CSS__*/"
_VENDOR_JS_PLACEHOLDER = "/*__ATLAS_VENDOR_JS__*/"
_JS_PLACEHOLDER = "/*__ATLAS_JS__*/"
_DATA_PLACEHOLDER = "__ATLAS_DATA_JSON__"
_TITLE_PLACEHOLDER = "__ATLAS_TITLE__"
_CLOSING_SCRIPT_RE = re.compile(r"</script", flags=re.IGNORECASE)


def _escape_json_for_script(raw_json: str) -> str:
    """Escape sequences that could prematurely terminate an inline script block.

    Args:
        raw_json: Compact JSON string produced by ``json.dumps``.

    Returns:
        JSON string safe to embed inside ``<script type="application/json">``.
    """

    # Neutralize closing script tags, HTML comments, and JS line separators.
    return (
        raw_json.replace("</", "<\\/")
        .replace("<!--", "<\\!--")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _read_asset(filename: str) -> str:
    """Read a UTF-8 asset file from the local ``web_assets`` directory.

    Args:
        filename: Relative asset filename inside ``WEB_ASSETS_DIR``.

    Returns:
        File contents as a Unicode string.

    Raises:
        FileNotFoundError: If the requested asset file does not exist.
    """
    asset_path = WEB_ASSETS_DIR / filename
    return asset_path.read_text(encoding="utf-8")


def _escape_js_for_inline_script(raw_js: str) -> str:
    """Neutralize closing script tags inside inline JavaScript bundles.

    Args:
        raw_js: Raw or minified JavaScript source text.

    Returns:
        JavaScript source safe to embed inside a ``<script>`` element.
    """
    return _CLOSING_SCRIPT_RE.sub(r"<\\/script", raw_js)


def _read_vendor_js() -> str:
    """Read and concatenate all locally installed visualization library bundles.

    Returns:
        Concatenated JavaScript source text with closing script tags escaped.

    Raises:
        FileNotFoundError: If any required vendor bundle is missing from ``node_modules``.
    """

    # Inline each vendor bundle in dependency order separated by explicit script boundaries.
    chunks: list[str] = []
    for rel_path in VENDOR_JS_BUNDLES:
        bundle_path = NODE_MODULES_DIR / rel_path
        escaped = _escape_js_for_inline_script(bundle_path.read_text(encoding="utf-8"))
        chunks.append(f"/* vendor: {rel_path} */\n{escaped};")
    return "\n".join(chunks)


def build_atlas_html(payload: dict[str, Any], out_path: Path) -> Path:
    """Assemble a single self-contained offline HTML cockpit file.

    Inlines ``atlas.css`` inside ``<style>``, local minified bundles for
    Cytoscape.js, ELK.js, cytoscape-elk, and D3.js plus ``atlas.js`` inside
    ``<script>``, and embeds ``payload`` inside
    ``<script id="atlas-data" type="application/json">`` with safe escaping so
    opening the output via ``file://`` requires no network requests and avoids
    CORS restrictions.

    Args:
        payload: Atlas data dictionary conforming to schema version ``"1.0"``.
        out_path: Destination filesystem path for the generated HTML file.

    Returns:
        The resolved ``out_path`` where the HTML file was written.

    Raises:
        FileNotFoundError: If any required web asset or vendor bundle is missing.
        TypeError: If ``payload`` contains non-JSON-serializable values.
    """

    # Load all bundled frontend assets and local vendor libraries from disk.
    template = _read_asset("atlas_template.html")
    css = _read_asset("atlas.css")
    vendor_js = _read_vendor_js()
    js = _escape_js_for_inline_script(_read_asset("atlas.js"))

    # Serialize payload compactly and guard against inline script breakout.
    raw_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    safe_json = _escape_json_for_script(raw_json)

    # Derive a human-readable document title escaped for HTML text context.
    repo_name = str(payload.get("repo_name") or "SCX")
    title = html.escape(f"{repo_name} Code Atlas | Interactive 4-Axis Blueprint", quote=True)

    # Replace placeholders directly to preserve literal braces in CSS and JS.
    document = (
        template.replace(_TITLE_PLACEHOLDER, title)
        .replace(_CSS_PLACEHOLDER, css)
        .replace(_VENDOR_JS_PLACEHOLDER, vendor_js)
        .replace(_JS_PLACEHOLDER, js)
        .replace(_DATA_PLACEHOLDER, safe_json)
    )

    # Ensure destination directory exists and persist UTF-8 output.
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(document, encoding="utf-8")
    return out_path
