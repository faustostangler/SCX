#!/usr/bin/env python3
"""CLI entrypoint for the SCX Code Atlas interactive cockpit and visual Git pipeline.

Uses Typer and Rich to dispatch `sync`, `rebuild`, `diff`, `open`, `watch`, and
`install-hook` subcommands to `code_atlas.pipeline`. Depends on `typer`, `rich`,
and the sibling `code_atlas` package. Exposes `app` and `main`, with no import
side effects.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from code_atlas.pipeline import (
    install_post_commit_hook,
    run_diff_bundle,
    run_sync,
    run_watch,
)

app = typer.Typer(
    name="code-atlas",
    help=(
        "Automated multi-zoom [bold cyan]SCX Code Atlas[/bold cyan]: "
        "interactive 4-axis Blueprint cockpit, temporal AST JSON, and visual Git history."
    ),
    no_args_is_help=True,
    rich_markup_mode="rich",
)

console = Console()

SrcRootOpt = Annotated[
    Path,
    typer.Option("--src-root", help="Repository-relative source root directory."),
]
TestsRootOpt = Annotated[
    Path,
    typer.Option("--tests-root", help="Repository-relative tests root directory."),
]
OutDirOpt = Annotated[
    Path,
    typer.Option("--out-dir", help="Destination directory for generated atlas artifacts."),
]
RootPkgOpt = Annotated[
    str,
    typer.Option("--root-pkg", help="Root Python package name."),
]
FormatsOpt = Annotated[
    str,
    typer.Option("--formats", help="Comma-separated image formats (jpg,svg,png)."),
]
StaticImagesOpt = Annotated[
    bool,
    typer.Option(
        "--static-images/--no-static-images",
        help="Render static Blueprint images via headless Chrome.",
    ),
]
IncludeWorktreeOpt = Annotated[
    bool,
    typer.Option(
        "--include-worktree/--no-worktree",
        help="Include uncommitted working tree changes as a synthetic WORKTREE entry.",
    ),
]
FromOpt = Annotated[
    str | None,
    typer.Option("--from", help="Optional exclusive base git reference."),
]
TargetOpt = Annotated[
    str,
    typer.Option("--target", help="Target git reference."),
]


def _parse_formats(raw: str) -> set[str]:
    """Parse and validate comma-separated output image formats.

    Args:
        raw: Comma-separated format string (allowed values: `jpg`, `svg`, `png`).

    Returns:
        Normalized lowercase set of requested output image extensions.

    Raises:
        typer.BadParameter: If any format token falls outside `{jpg, svg, png}`.
    """

    # Normalize comma-separated format tokens and reject unsupported extensions
    allowed = {"jpg", "svg", "png"}
    formats = {part.strip().lower() for part in raw.split(",") if part.strip()}
    unknown = formats - allowed
    if unknown:
        raise typer.BadParameter(f"Unsupported image format(s): {', '.join(sorted(unknown))}")
    return formats


def _render_stats_table(title: str, stats: dict[str, int], out_dir: Path) -> None:
    """Display a Rich summary table of pipeline execution metrics."""

    # Build a two-column Rich table from numeric pipeline statistics
    table = Table(title=title, show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="bold")
    table.add_column("Value", justify="right", style="green")
    for key, value in stats.items():
        table.add_row(key, str(value))
    table.add_row("out_dir", str(out_dir))
    console.print(table)


@app.command()
def sync(
    src_root: SrcRootOpt = Path("src/scx"),
    tests_root: TestsRootOpt = Path("tests"),
    out_dir: OutDirOpt = Path("docs/diagrams"),
    root_pkg: RootPkgOpt = "scx",
    base_rev: FromOpt = None,
    target: TargetOpt = "HEAD",
    include_worktree: IncludeWorktreeOpt = True,
    static_images: StaticImagesOpt = False,
    formats: FormatsOpt = "jpg,svg",
) -> None:
    """Incrementally sync `atlas_data.json`, `atlas.html`, and Markdown dossiers."""

    # Parse image formats and run incremental atlas sync
    parsed_formats = _parse_formats(formats)
    stats = run_sync(
        src_root=src_root,
        tests_root=tests_root,
        out_dir=out_dir,
        root_pkg=root_pkg,
        base=base_rev,
        target=target,
        formats=parsed_formats,
        emit_images=static_images,
        include_worktree=include_worktree,
        force_rebuild=False,
    )

    # Render concise terminal summary table
    _render_stats_table("SCX Code Atlas — Sync Complete", stats, out_dir)


@app.command()
def rebuild(
    src_root: SrcRootOpt = Path("src/scx"),
    tests_root: TestsRootOpt = Path("tests"),
    out_dir: OutDirOpt = Path("docs/diagrams"),
    root_pkg: RootPkgOpt = "scx",
    base_rev: FromOpt = None,
    target: TargetOpt = "HEAD",
    include_worktree: IncludeWorktreeOpt = True,
    static_images: StaticImagesOpt = False,
    formats: FormatsOpt = "jpg,svg",
) -> None:
    """Clean wipe and full rebuild of all Code Atlas artifacts from root to target."""

    # Parse image formats and run full forced rebuild across history
    parsed_formats = _parse_formats(formats)
    stats = run_sync(
        src_root=src_root,
        tests_root=tests_root,
        out_dir=out_dir,
        root_pkg=root_pkg,
        base=base_rev,
        target=target,
        formats=parsed_formats,
        emit_images=static_images,
        include_worktree=include_worktree,
        force_rebuild=True,
    )

    # Render concise terminal summary table
    _render_stats_table("SCX Code Atlas — Rebuild Complete", stats, out_dir)


@app.command()
def diff(
    base: Annotated[
        str,
        typer.Argument(help="Base git ref (e.g. main, 72426f5, HEAD)."),
    ],
    target: Annotated[
        str,
        typer.Argument(help="Target git ref or WORKTREE."),
    ] = "HEAD",
    src_root: SrcRootOpt = Path("src/scx"),
    tests_root: TestsRootOpt = Path("tests"),
    out_dir: OutDirOpt = Path("docs/diagrams"),
    root_pkg: RootPkgOpt = "scx",
    static_images: StaticImagesOpt = False,
    formats: FormatsOpt = "jpg,svg",
) -> None:
    """Generate an ad-hoc visual diff dossier between two git revisions."""

    # Parse image formats and emit ad-hoc diff bundle under out_dir/diff
    parsed_formats = _parse_formats(formats)
    stats = run_diff_bundle(
        src_root=src_root,
        tests_root=tests_root,
        out_dir=out_dir,
        base=base,
        target=target,
        root_pkg=root_pkg,
        formats=parsed_formats,
        emit_images=static_images,
    )

    # Render diff summary metrics table
    _render_stats_table(f"SCX Code Atlas — Diff ({base}..{target})", stats, out_dir / "diff")


@app.command(name="open")
def open_atlas(
    out_dir: OutDirOpt = Path("docs/diagrams"),
    launch: Annotated[
        bool,
        typer.Option("--launch", help="Launch the generated atlas.html in the default browser."),
    ] = False,
) -> None:
    """Print the clickable `file://` URL and absolute path of `atlas.html`."""

    # Verify cockpit file exists before printing URI or launching browser
    atlas_path = (out_dir / "atlas.html").resolve()
    if not atlas_path.exists():
        console.print(
            Panel(
                f"[red]Missing cockpit file:[/red] {atlas_path}\n"
                "Run `uv run --no-sync python scripts/run_code_atlas.py rebuild` first.",
                title="SCX Code Atlas",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    uri = atlas_path.as_uri()
    console.print(
        Panel(
            f"[bold]Path:[/bold] {atlas_path}\n[bold]URL:[/bold]  [link={uri}]{uri}[/link]",
            title="SCX Code Atlas Cockpit",
            border_style="cyan",
        )
    )

    # Open browser only when explicitly requested
    if launch:
        typer.launch(uri)


@app.command()
def watch(
    src_root: SrcRootOpt = Path("src/scx"),
    tests_root: TestsRootOpt = Path("tests"),
    out_dir: OutDirOpt = Path("docs/diagrams"),
    root_pkg: RootPkgOpt = "scx",
    interval: Annotated[
        int,
        typer.Option("--interval", min=1, help="Polling interval in seconds."),
    ] = 300,
    include_worktree: IncludeWorktreeOpt = True,
    static_images: StaticImagesOpt = False,
    formats: FormatsOpt = "jpg,svg",
) -> None:
    """Poll git HEAD periodically and run incremental sync with timestamped status."""

    # Validate formats and announce polling loop with current timestamp
    parsed_formats = _parse_formats(formats)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    console.print(
        f"[dim]{ts}[/dim] [cyan]Watching git HEAD every {interval}s (Ctrl+C to stop)...[/cyan]"
    )
    run_watch(
        src_root=src_root,
        tests_root=tests_root,
        out_dir=out_dir,
        interval_seconds=interval,
        root_pkg=root_pkg,
        formats=parsed_formats,
        emit_images=static_images,
        include_worktree=include_worktree,
    )


@app.command(name="install-hook")
def install_hook() -> None:
    """Install an idempotent `.git/hooks/post-commit` hook for background sync."""

    # Install hook at current repository root and report path
    hook_path = install_post_commit_hook(Path.cwd())
    console.print(
        Panel(
            f"[green]Installed post-commit hook at:[/green] {hook_path}\n"
            "[dim]Runs:[/dim] uv run --no-sync python scripts/run_code_atlas.py sync "
            ">/dev/null 2>&1 &",
            title="SCX Code Atlas Hook",
            border_style="green",
        )
    )


def main(argv: list[str] | None = None) -> int:
    """Invoke the Typer CLI application and return a numeric exit status.

    Args:
        argv: Optional explicit argument list; defaults to `sys.argv[1:]` when None.

    Returns:
        Process exit status code (`0` on success, non-zero on error).
    """

    # Dispatch via Typer standalone_mode=False so callers/tests receive exit codes cleanly
    try:
        app(args=argv, standalone_mode=False)
    except typer.Exit as exc:
        return exc.exit_code
    return 0


if __name__ == "__main__":
    app()
