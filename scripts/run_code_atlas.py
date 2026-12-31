#!/usr/bin/env python3
"""CLI entrypoint for the SCX Code Atlas diagram and visual Git history pipeline.

Dispatches `sync`, `rebuild`, `diff`, `watch`, and `install-hook` subcommands to
`code_atlas.pipeline`. Depends on `argparse` and the sibling `code_atlas` package.
Exposes `main`, with no import side effects.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from code_atlas.pipeline import (
    install_post_commit_hook,
    run_diff_bundle,
    run_sync,
    run_watch,
)


def _add_common_flags(parser: argparse.ArgumentParser) -> None:
    """Register shared source/output/format flags."""

    # Register source, output, and package root paths
    parser.add_argument("--src-root", type=Path, default=Path("src/scx"), help="Source root.")
    parser.add_argument("--tests-root", type=Path, default=Path("tests"), help="Tests root.")
    parser.add_argument(
        "--out-dir", type=Path, default=Path("docs/diagrams"), help="Output directory."
    )
    parser.add_argument("--root-pkg", default="scx", help="Root Python package name.")

    # Register image format and rendering toggle flags
    parser.add_argument(
        "--formats",
        default="jpg,svg",
        help="Comma-separated image formats (jpg,svg,png).",
    )
    parser.add_argument(
        "--no-images",
        action="store_true",
        help="Skip headless Chrome image rendering (Markdown + Mermaid only).",
    )


def _parse_formats(raw: str) -> set[str]:
    """Parse and validate comma-separated output image formats.

    Args:
        raw: Comma-separated format string (allowed values: `jpg`, `svg`, `png`).

    Returns:
        Normalized lowercase set of requested output image extensions.

    Raises:
        SystemExit: If any format token falls outside `{jpg, svg, png}`.
    """

    # Normalize comma-separated format tokens and reject unsupported extensions
    allowed = {"jpg", "svg", "png"}
    formats = {part.strip().lower() for part in raw.split(",") if part.strip()}
    unknown = formats - allowed
    if unknown:
        raise SystemExit(f"Unsupported image format(s): {', '.join(sorted(unknown))}")
    return formats


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and dispatch the requested Code Atlas subcommand.

    Args:
        argv: Optional explicit argument list; defaults to `sys.argv[1:]` when None.

    Returns:
        Process exit status code (`0` on success, `1` on unknown command).
    """

    # Configure CLI parser and subcommands for all atlas operations
    parser = argparse.ArgumentParser(
        description="Automated multi-zoom Mermaid Code Atlas & visual Git history generator."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_sync = sub.add_parser("sync", help="Incremental sync (new/changed diagrams only).")
    _add_common_flags(p_sync)
    p_sync.add_argument("--from", dest="base_rev", default=None, help="Optional base git ref.")
    p_sync.add_argument("--target", default="HEAD", help="Target git ref (default: HEAD).")

    p_rebuild = sub.add_parser("rebuild", help="Clean rebuild of all commits from root to HEAD.")
    _add_common_flags(p_rebuild)
    p_rebuild.add_argument("--from", dest="base_rev", default=None, help="Optional base git ref.")
    p_rebuild.add_argument("--target", default="HEAD", help="Target git ref (default: HEAD).")

    p_diff = sub.add_parser("diff", help="Generate ad-hoc diff dossier between git revisions.")
    _add_common_flags(p_diff)
    p_diff.add_argument("base", help="Base git ref (e.g. main, 72426f5, HEAD).")
    p_diff.add_argument("target", nargs="?", default="HEAD", help="Target git ref or WORKTREE.")

    p_watch = sub.add_parser("watch", help="Poll git HEAD periodically and auto-sync.")
    _add_common_flags(p_watch)
    p_watch.add_argument("--interval", type=int, default=300, help="Polling interval in seconds.")

    sub.add_parser("install-hook", help="Install idempotent git post-commit hook.")

    args = parser.parse_args(argv)

    # Handle hook installation without requiring image format parsing
    if args.cmd == "install-hook":
        hook_path = install_post_commit_hook(Path.cwd())
        print(f"Installed post-commit hook at {hook_path}")
        return 0

    # Parse shared rendering format options for sync, rebuild, diff, and watch
    formats = _parse_formats(args.formats)
    emit_images = not args.no_images

    # Run incremental sync or full clean rebuild across commit history
    if args.cmd in {"sync", "rebuild"}:
        stats = run_sync(
            src_root=args.src_root,
            tests_root=args.tests_root,
            out_dir=args.out_dir,
            root_pkg=args.root_pkg,
            base=args.base_rev,
            target=args.target,
            formats=formats,
            emit_images=emit_images,
            force_rebuild=(args.cmd == "rebuild"),
        )
        print(
            f"[{args.cmd}] commits={stats['commits']} symbols={stats['symbols']} "
            f"rendered={stats['rendered']} cached={stats['cached']} out={args.out_dir}"
        )
        return 0

    # Run ad-hoc visual diff bundle between two git references
    if args.cmd == "diff":
        stats = run_diff_bundle(
            src_root=args.src_root,
            tests_root=args.tests_root,
            out_dir=args.out_dir,
            base=args.base,
            target=args.target,
            root_pkg=args.root_pkg,
            formats=formats,
            emit_images=emit_images,
        )
        print(
            f"[diff] deltas={stats['deltas']} rendered={stats['rendered']} "
            f"cached={stats['cached']} out={args.out_dir / 'diff'}"
        )
        return 0

    # Poll HEAD continuously for new commits and auto-sync diagrams
    if args.cmd == "watch":
        run_watch(
            src_root=args.src_root,
            tests_root=args.tests_root,
            out_dir=args.out_dir,
            interval_seconds=args.interval,
            root_pkg=args.root_pkg,
            formats=formats,
            emit_images=emit_images,
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
