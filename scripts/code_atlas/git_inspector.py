"""Git history and tree inspection helpers backed by `git` CLI subprocess calls.

Provides chronological commit enumeration, tree listing, and revision-scoped file
reading supporting both Git revisions and the live `"WORKTREE"` sentinel. Depends
on `subprocess`, `re`, and `.models.CommitInfo`. Exposes `format_filename_timestamp`,
`list_commits`, `list_tree_files`, `read_file_at_rev`, and `get_head_info`, with
no import side effects.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .models import CommitInfo

_REF_PATTERN = re.compile(r"\b(?:ADR|SPEC)-\d{4}\b")


def format_filename_timestamp(iso_date: str) -> str:
    """Convert Git `%ai` timestamp (`YYYY-MM-DD HH:MM:SS +ZZZZ`) to filesystem-safe form.

    Args:
        iso_date: Author date string emitted by `git log --format=%ai`.

    Returns:
        Timestamp formatted as `YYYY-MM-DD HH-MM-SS` safe for directory names.

    Raises:
        ValueError: If `iso_date` lacks separate date and time components.
    """

    # Split git '%ai' date and time fields and replace colons for filename safety
    parts = iso_date.strip().split()
    if len(parts) < 2:
        raise ValueError(f"Unexpected git date format: {iso_date!r}")
    return f"{parts[0]} {parts[1].replace(':', '-')}"


def _list_commit_changed_files(sha: str) -> tuple[tuple[str, str], ...]:
    """Return `(status, repo_relative_path)` pairs changed by a single commit.

    Args:
        sha: Commit hash passed to `git diff-tree --root`.

    Returns:
        Tuple of single-letter Git status and repo-relative POSIX path pairs.

    Raises:
        subprocess.CalledProcessError: If `git diff-tree` exits non-zero.
    """

    # Query git diff-tree for status letters and repo-relative file paths
    out = subprocess.check_output(
        ["git", "diff-tree", "--no-commit-id", "--name-status", "-r", "--root", sha],
        text=True,
    )

    # Parse each tab-delimited line into a (status, path) pair
    items: list[tuple[str, str]] = []
    for line in out.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0][0]
        repo_path = parts[-1]
        items.append((status, repo_path))
    return tuple(items)


def list_commits(base: str | None, target: str) -> list[CommitInfo]:
    """List commits chronologically from `base` (exclusive) to `target` (inclusive).

    Args:
        base: Optional lower-bound Git ref; when None, walks from repository root.
        target: Upper-bound Git ref (inclusive).

    Returns:
        Chronologically ordered list of `CommitInfo` records hydrated with ADR/SPEC
        references and changed file lists.

    Raises:
        subprocess.CalledProcessError: If `git log` or `git diff-tree` fails.
        ValueError: If any commit emits an unparseable timestamp.
    """

    # Build chronological git log command delimited by ASCII unit/record separators
    rev_range = f"{base}..{target}" if base else target
    fmt = "%H%x1f%h%x1f%P%x1f%ai%x1f%an%x1f%s%x1f%b%x1e"
    out = subprocess.check_output(
        ["git", "log", "--reverse", f"--format={fmt}", rev_range],
        text=True,
    )

    # Hydrate each raw log record with ADR/SPEC references and changed file list
    commits: list[CommitInfo] = []
    for raw in out.split("\x1e"):
        raw = raw.strip()
        if not raw:
            continue
        fields = raw.split("\x1f")
        sha, short_sha, parents_str, iso_date, author, subject = fields[:6]
        body = fields[6].strip() if len(fields) > 6 else ""
        parent = parents_str.split()[0] if parents_str.strip() else None
        refs = tuple(sorted(set(_REF_PATTERN.findall(f"{subject}\n{body}"))))
        changed_files = _list_commit_changed_files(sha)
        commits.append(
            CommitInfo(
                sha=sha,
                short_sha=short_sha,
                parent=parent,
                iso_date=iso_date.strip(),
                file_ts=format_filename_timestamp(iso_date),
                author=author.strip(),
                subject=subject.strip(),
                body=body,
                refs=refs,
                changed_files=changed_files,
            )
        )
    return commits


def list_tree_files(rev: str, prefix: str) -> list[str]:
    """List sorted repo-relative file paths under `prefix` at a Git rev or `WORKTREE`.

    Args:
        rev: Git commit/ref, or `"WORKTREE"` to inspect files directly on disk.
        prefix: Repo-relative directory prefix to enumerate.

    Returns:
        Sorted POSIX paths of files under `prefix`, or empty list if absent.
    """

    # Handle live working tree enumeration directly from disk
    if rev == "WORKTREE":
        base = Path(prefix)
        if not base.exists():
            return []
        return sorted(p.as_posix() for p in base.rglob("*") if p.is_file())

    # Fall back to git ls-tree for committed revisions
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", rev, "--", prefix],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return sorted(line.strip() for line in proc.stdout.splitlines() if line.strip())


def read_file_at_rev(rev: str | None, repo_path: str) -> str | None:
    """Read UTF-8 file content at a Git revision or live `WORKTREE`.

    Args:
        rev: Git commit/ref, `"WORKTREE"`, or None.
        repo_path: Repo-relative POSIX path of the target file.

    Returns:
        Decoded UTF-8 file text, or None if `rev` is None or the file is absent.
    """

    # Guard missing revision sentinel and handle working-tree reads directly
    if rev is None:
        return None
    if rev == "WORKTREE":
        path = Path(repo_path)
        if not path.exists():
            return None
        return path.read_text(encoding="utf-8")

    # Fetch committed blob content via git show
    proc = subprocess.run(
        ["git", "show", f"{rev}:{repo_path}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout


def get_head_info() -> tuple[str, bool]:
    """Query abbreviated HEAD commit SHA and working-tree cleanliness.

    Returns:
        Tuple `(short_head_sha, is_working_tree_dirty)`.

    Raises:
        subprocess.CalledProcessError: If `git rev-parse` or `git status` fails.
    """

    # Query abbreviated HEAD SHA and check whether working tree has pending changes
    short_sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    status = subprocess.check_output(["git", "status", "--porcelain"], text=True)
    return short_sha, bool(status.strip())
