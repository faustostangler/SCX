# Summa Chrestorum X (SCX)

**Summa Chrestorum X (SCX)** is a **domain-agnostic**, three-layer **Neuro-Symbolic Knowledge Compiler** structured as a **Hub-and-Spoke architecture**, distilling heterogeneous corpora into an immutable, content-addressed epistemic Hub that drives independent, one-way multimodal Spoke projections for any domain `X`.

Built as a **build-to-learn** exemplar of Hexagonal Architecture, Domain-Driven Design (DDD), and the Doctor Stangler Method (LADR-first, Classical TDD Red-Green-Refactor, 0 surviving mutants in core domain/application).

## Three-Layer Hub-and-Spoke Architecture

- **Layer 0 — Evidence & Canonization:** Declarative `DomainProfile` (*Dual-Start*: generic or guided initial research → disposable `Seed Index` + deep per-leaf acquisition → unified, deduplicated `Source Corpus` with `SourceTier` & `Attribute Tree`) → `RAPTOR` + lean `GraphRAG` + Entity Resolution (`RapidFuzz`/`Splink`) + Conflict Ledger → topologically ordered **`MECE-DAG`** → multi-persona `STORM`/`CRAG` expansion & Gate 1.
- **Layer 1 — Immutable Neuro-Symbolic Hub (Epistemic SSOT IR):** Content-addressed **`CanonicalLeaf`** with composite digests (`LeafDigests`: `leafHash`, `proseHash`, `claimsHash`, `rdfHash`), coupling citation-grounded technical prose, **`AtomicClaim ↔ Qualified RDF-star Triples`** (`VERIFIED` | `CONTESTED`), and isolated `OpenGap` hypotheses (excluded from RDF-star).
- **Layer 2 — Independent One-Way Multimodal Spoke Projections:**
  - **Ontology Spoke:** Closed-world `SHACL` (`staging` + quarantine queue) → `OWL 2 RL` (`reasonable`) → atomic `Oxigraph` Named Graphs.
  - **Second Brain Spoke (PES):** Atomic Notes (Markdown/Obsidian), graph backlinks, claim provenance, and `OpenGaps`.
  - **Educational Video Spoke:** *Elementar + Veritasium* storytelling → `Storyboard IR` (mandatory `claim_refs[]` + Gate 2 Factual Drift) → `Teleprompter` (Gate 3 TTS) + `WhisperX` → `Manim` + `Remotion` (Gate 4 DOM QA) → MP4 *(plus one-way `NotebookLM` adapter)*.

## Engineering Governance

- **Inside-Out (Domain-First):** Pure deterministic Functional Core (`domain`) with zero framework or I/O dependencies; thin Mutable Shell (`application`) orchestrating abstract Ports; concrete Adapters behind Anti-Corruption Layers (`infrastructure`); thin Humble Object entrypoints (`presentation`).
- **LADR Textbook & Build-to-Learn Guides:** Architectural decisions are recorded in [`docs/adr/`](docs/adr/README.md) and study guides in [`docs/guides/`](docs/guides/).

## Quality Gate

```bash
uv sync
uv run ruff check .
uv run mypy src
uv run lint-imports
uv run pytest
```
