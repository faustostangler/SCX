# SCX Code Atlas — Automated Visual History

Latest snapshot: `f25b0f5` | Commits indexed: `14` | Tracked symbols: `40` | Tests: `49`

## Primary Views

* [Interactive 4-Axis Blueprint Cockpit](atlas.html) — Self-contained offline HTML cockpit with Blueprint Graph, Treemap, DSM Matrix, Forest-to-Leaf Tree, Analytics, Time-travel Diff, Lenses, and Zoom-4 Leaf Inspector.
* [Canonical Temporal AST JSON](atlas_data.json) — Machine-readable temporal snapshot and lineage dataset (`schema_version: "1.0"`).
* [Strategic Overview](strategic/STRATEGIC_OVERVIEW.md) — Hub-and-Spoke context health, readiness matrix, evolution timeline, growth chart, and ADR/SPEC links.
* [Latest 4-Zoom Code Atlas](latest/CODE_ATLAS.md) — Architecture, dependencies, class contracts, behavioral call/raise graph, and clickable Zoom-4 symbol tree.
* [Full Git History Index](history/INDEX.md) — Dated per-commit dossiers (`YYYY-MM-DD HH-MM-SS <hash>/`) with JPG/SVG visuals and symbol lineage.

## Regeneration Commands

```bash
# Incremental sync (generates atlas.html, atlas_data.json, and Markdown)
uv run --no-sync python scripts/run_code_atlas.py sync

# Full clean rebuild from commit 1 to HEAD (add --static-images for JPG/SVG)
uv run --no-sync python scripts/run_code_atlas.py rebuild

# Ad-hoc diff bundle against working tree
uv run --no-sync python scripts/run_code_atlas.py diff HEAD WORKTREE

# Print clickable URL for atlas.html (add --launch to open browser)
uv run --no-sync python scripts/run_code_atlas.py open

# Periodic watcher (every 5 minutes)
uv run --no-sync python scripts/run_code_atlas.py watch --interval 300

# Optional git post-commit hook
uv run --no-sync python scripts/run_code_atlas.py install-hook
```
