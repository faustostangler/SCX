# Summa Chrestorum X (SCX)

**Summa Chrestorum X (SCX)** is a **domain-agnostic**, three-layer **Neuro-Symbolic Knowledge Compiler** structured as a **Hub-and-Spoke architecture**. Independent `SC` installations compile heterogeneous corpora, clinical records, time series, and structured financial statements via pluggable **`OntologyPacks`** (`OntologyPackPort`) into isolated per-domain stores (`data/<x_id>/`) backed by an immutable epistemic Hub, a universal **`SCX Core`** upper grammar, calibrated **`SSSOM`** reference alignments, and independent one-way Spoke projections.

Built as a **build-to-learn** exemplar of Hexagonal Architecture, Domain-Driven Design (DDD), and the Doctor Stangler Method (YADR-first, Classical TDD Red-Green-Refactor, 0 surviving mutants in core domain/application).

## Three-Layer Hub-and-Spoke Architecture

* **Layer 0 (Evidence, Compliance & Iterative Canonization):**
  * Declarative `DomainProfile` composing `1..N` reusable **`OntologyPacks`** (`OntologyPackPort`, standardized `scx:<Class>` and `<pack>:<Term>` URIs compatible with future `LinkML` adoption) subordinated via `rdfs:subClassOf` / `rdfs:subPropertyOf` to the universal **`SCX Core`** upper grammar (`7` `BFO`-aligned disjoint root branches plus `4` fixed subclasses — `Agent`, `Claim`, `Measurement`, `NormativeRule` — `13` structural predicates, `PROV-O`, `SKOS`, `EDTF`, `UCUM`/`ISO 4217`).
  * `compliance` (LGPD Art. 11 de-identification, Forgettable Payloads, fail-closed PHI egress guard) + `discovery` (web/YouTube + `ScholarlySearchPort` API/local mirror, two-level screening, citation snowballing) + `ingestion` (native layout/XML/XBRL parsing via `Docling`/`JATS`/`BioC`, preservation of native source codes, `FrameRouter` + `AttributeTree`, `SourceTier` intra-tier Evidence Pyramid, 3-layer deduplication, retraction detection, normalized `DuckDB`/`Parquet` numerical tables).
  * Bounded iterative `taxonomy` (`wave 0..max_waves` until novelty/evidence saturation using `MeSH`, `RAPTOR`, `GraphRAG Enxuto` / `KET-RAG`, `PageRank`/`Leiden` in `rustworkx`, **Step 1** `SCX Core`-typed local concept consolidation via `RapidFuzz` + `Splink`, and bitemporal `Conflict Ledger`) → saturated **`MECE-DAG v(K)`** → per-leaf `synthesis` (`CorpusRetrieverPort`, multi-persona `STORM`/`CRAG`, and Gate 1).
* **Layer 1 (Immutable Neuro-Symbolic Hub / Epistemic SSOT IR):** Content-addressed **`CanonicalLeaf`** with composite digests (`LeafDigests`: `leafHash`, `proseHash`, `claimsHash`, `rdfHash`), coupling citation-grounded prose and **`AtomicClaims`** (`TBox`) while isolating `OpenGap` hypotheses outside RDF 1.2; both `TBox` claims and direct de-identified structured records (`ABox`) converge through the standalone **`EpistemicUnit`** Published Language.
* **Layer 2 (Independent One-Way Spokes & Thin Exporters):**
  * **Ontology Spoke (`ontology`):** `EpistemicUnit` + `OntologyPackPort` → `Qualified RDF 1.2 Triples` (*n-ary* `scx:Process` events, `VERIFIED` | `CONTESTED` | `ALLEGED`, bitemporal/`EDTF`) → Closed-World `SHACL` (`staging` + `Quarantine Queue`) → `OWL 2 RL` (`reasonable`) → atomic `Oxigraph` Named Graphs (`curated`, `case_records`, `inferred`, `tombstones`) + **Step 2** calibrated **`SSSOM` Alignment** (`exactMatch`, `broadMatch`, `closeMatch` against local `SQLite`/`DuckDB` transitive-closure catalogs such as `SNOMED CT`, `LOINC`, `IFRS/XBRL`, `Wikidata`) enabling linear-cost intra-ecosystem cooperation.
  * **Reasoning Spoke (`reasoning`):** Multi-hop graph traversal & cycle detection (`SPARQL` + `rustworkx`), quantitative event/time-series & accounting `DRE` algebraic validation/correlation (`DuckDB`/`Polars`), constraint optimization (`Z3` / `OR-Tools CP-SAT`), and symbolic rule/concept discovery (`AMIE 3` / `FCA`).
  * **Educational Video Spokes (`pedagogy` + `production`):** *Elementar + Veritasium* storytelling → `Storyboard IR` (`claim_refs[]` + Gate 2 Factual Drift) → `Teleprompter` (Gate 3 TTS) + `WhisperX` → `Manim` + `Remotion` (Gate 4 DOM QA) → MP4 *(plus one-way `NotebookLM` adapter)*.
  * **Thin One-Way Exporters (`pes_export` & `compendium_export`):** Obsidian Atomic Notes (`vault/SCX/<domain>/` with backlinks and `OpenGaps`) and Living Compendium treatises (Markdown/HTML/PDF/LaTeX/EPUB) assembled in `MECE-DAG` topological order.

## Engineering Governance

* **Modular Monolith & Bounded Contexts:** 10 Bounded Contexts (`domain_profile`, `compliance`, `discovery`, `ingestion`, `taxonomy`, `synthesis`, `ontology`, `pedagogy`, `production`, `reasoning`) + 2 thin exporters (`pes_export`, `compendium_export`) + minimal `shared_kernel` + scoped `epistemic_contracts` (`src/scx/contracts/epistemic/`), enforced mechanically via `import-linter` with optional dependency groups (`[ontology]`, `[solver]`, `[video]`).
* **Inside-Out (Domain-First):** Pure deterministic Functional Core (`domain`) with zero framework or I/O dependencies; thin Mutable Shell (`application`) orchestrating abstract Ports; concrete Adapters behind Anti-Corruption Layers (`infrastructure`); thin Humble Object entrypoints (`presentation`).
* **Architecture Artifacts:** C4 diagrams in [`docs/architecture/c4-context-and-containers.md`](docs/architecture/c4-context-and-containers.md), context boundaries in [`CONTEXT-MAP.md`](CONTEXT-MAP.md), Ubiquitous Language in [`docs/GLOSSARY.md`](docs/GLOSSARY.md), YADR textbook in [`docs/adr/`](docs/adr/README.md) (governed by [`ADR-0001`](docs/adr/ADR-0001-yadr-format-and-pre-yadr-minutes.md)), and **pre-YADR Working Group Minutes** in [`docs/minutes/`](docs/minutes/).

## Quality Gate

```bash
uv sync
uv run ruff check .
uv run mypy src
uv run lint-imports
uv run pytest
```
