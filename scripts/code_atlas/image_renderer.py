"""Batch Mermaid to SVG/JPG/PNG renderer wrapper with SHA-256 content-hash caching.

Filters queued `RenderJob` items against persisted content digests and invokes
the sibling Node CDP script (`renderer/render_mermaid.mjs`) once per batch to
amortize headless Chrome startup. Depends on `subprocess`, `tempfile`, Node.js,
and `.models.RenderJob`. Exposes `compute_code_hash` and `render_jobs`, with no
import side effects.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from .models import RenderJob

_RENDERER_SCRIPT = Path(__file__).resolve().parent / "renderer" / "render_mermaid.mjs"
_STYLE_VERSION = "blueprint-v2"


def compute_code_hash(code: str, title: str = "", subtitle: str = "") -> str:
    """Return SHA-256 hex digest of Mermaid source, header metadata, and style version."""
    payload = f"{_STYLE_VERSION}\n{title}\n{subtitle}\n{code}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def render_jobs(
    jobs: list[RenderJob],
    cache: dict[str, str],
    out_dir: Path,
) -> tuple[int, int]:
    """Render only missing or changed Mermaid jobs in a single headless Chrome batch.

    Mutates `cache` in place with verified SHA-256 digests for every newly rendered
    output path and removes the temporary manifest file on exit.

    Args:
        jobs: Sequence of queued `RenderJob` specifications.
        cache: Mutable mapping of `out_dir`-relative POSIX output paths to SHA-256 digests.
        out_dir: Root diagram output directory used to normalize cache keys.

    Returns:
        Tuple `(rendered_count, cache_hit_count)`.

    Raises:
        RuntimeError: If the Node CDP renderer exits non-zero or produces an SVG,
            JPEG, or PNG missing its expected header/tag.
    """

    # Partition jobs into fresh cache hits versus pending renders
    pending: list[RenderJob] = []
    pending_hashes: list[tuple[RenderJob, str]] = []
    skipped = 0

    for job in jobs:
        digest = compute_code_hash(job.code, job.title, job.subtitle)
        outputs = [p for p in (job.svg_path, job.jpg_path, job.png_path) if p is not None]
        if not outputs:
            continue
        all_fresh = True
        for out_path in outputs:
            rel_key = _cache_key(out_path, out_dir)
            if not out_path.exists() or cache.get(rel_key) != digest:
                all_fresh = False
                break
        if all_fresh:
            skipped += 1
        else:
            pending.append(job)
            pending_hashes.append((job, digest))

    if not pending:
        return 0, skipped

    # Serialize pending jobs to a temporary manifest consumed by the Node CDP renderer
    payload = {
        "jobs": [
            {
                "id": job.diagram_id,
                "code": job.code,
                "title": job.title,
                "subtitle": job.subtitle,
                "svg": str(job.svg_path.resolve()) if job.svg_path else None,
                "jpg": str(job.jpg_path.resolve()) if job.jpg_path else None,
                "png": str(job.png_path.resolve()) if job.png_path else None,
            }
            for job in pending
        ]
    }

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".json", prefix="scx_atlas_manifest_", delete=False, encoding="utf-8"
    ) as tmp:
        json.dump(payload, tmp)
        manifest_path = Path(tmp.name)

    # Run headless Chrome batch renderer and remove temp manifest regardless of outcome
    try:
        proc = subprocess.run(
            ["node", str(_RENDERER_SCRIPT), str(manifest_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Mermaid renderer failed (exit {proc.returncode}):\n"
                f"STDOUT: {proc.stdout}\nSTDERR: {proc.stderr}"
            )
    finally:
        manifest_path.unlink(missing_ok=True)

    # Validate rendered output headers/tags before recording digests in cache
    for job, digest in pending_hashes:
        if job.jpg_path is not None:
            header = job.jpg_path.read_bytes()[:2]
            if header != b"\xff\xd8":
                raise RuntimeError(f"Rendered JPEG has invalid header: {job.jpg_path}")
            cache[_cache_key(job.jpg_path, out_dir)] = digest
        if job.svg_path is not None:
            svg_text = job.svg_path.read_text(encoding="utf-8")
            if "<svg" not in svg_text:
                raise RuntimeError(f"Rendered SVG missing <svg> tag: {job.svg_path}")
            cache[_cache_key(job.svg_path, out_dir)] = digest
        if job.png_path is not None:
            header = job.png_path.read_bytes()[:4]
            if header != b"\x89PNG":
                raise RuntimeError(f"Rendered PNG has invalid header: {job.png_path}")
            cache[_cache_key(job.png_path, out_dir)] = digest

    return len(pending), skipped


def _cache_key(path: Path, out_dir: Path) -> str:
    """Return a stable cache key relative to out_dir when possible."""

    # Normalize path relative to out_dir so cache stays portable across clones
    try:
        return path.resolve().relative_to(out_dir.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
