# SCX Code Atlas — Automated Visual History

Latest snapshot: `613aeba` | Commits indexed: `13` | Tracked symbols: `40` | Tests: `49`

## Primary Views

* [Strategic Overview](strategic/STRATEGIC_OVERVIEW.md) — Hub-and-Spoke context health, readiness matrix, evolution timeline, growth chart, and ADR/SPEC links.
* [Latest 4-Zoom Code Atlas](latest/CODE_ATLAS.md) — Architecture, dependencies, class contracts, behavioral call/raise graph, and clickable Zoom-4 symbol tree.
* [Full Git History Index](history/INDEX.md) — Dated per-commit dossiers (`YYYY-MM-DD HH-MM-SS <hash>/`) with JPG/SVG visuals and symbol lineage.

## Regeneration Commands

```bash
# Incremental sync (renders only new or changed diagrams)
python3 scripts/run_code_atlas.py sync

# Full clean rebuild from commit 1 to HEAD
python3 scripts/run_code_atlas.py rebuild

# Ad-hoc diff bundle against working tree
python3 scripts/run_code_atlas.py diff HEAD WORKTREE

# Periodic watcher (every 5 minutes)
python3 scripts/run_code_atlas.py watch --interval 300

# Optional git post-commit hook
python3 scripts/run_code_atlas.py install-hook
```
