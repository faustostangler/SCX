---
id: ADR-0002
title: "Three-Layer Hub-and-Spoke Modular Monolith Topology"
status: Accepted
date: 2026-12-27
decision_makers:
  - "Fausto Stangler (Lead Architect)"
  - "Antigravity (Principal Socio-Technical Architect)"
context: "cross-cutting"
subdomain_tier: core-genesis
kiss_tier: full-hexagonal
gates:
  ddia: true          # Defines System of Record vs per-domain rebuildable Derived Data stores
  cross_context: true # Defines 10 Bounded Contexts, 2 thin exporters, and import-linter boundaries
  sre: false          # Runtime orchestration, retries, and CLI/Temporal execution covered in dedicated orchestration ADR
  tmac: false         # LGPD Forgettable Payloads, PHI egress guard, and STRIDE/LINDDUN covered in dedicated compliance ADR
  formal: false       # SHACL closed-world gate, Hypothesis state machines, and TCB ledger covered in dedicated verification ADR
  llm: false          # LlmPort, Langfuse telemetry, and Eval rubrics covered in dedicated LLM ADR
supersedes: []
related:
  - ADR-0001
pre_yadr_minutes:
  - "006"
  - "009"
---

# ADR-0002: Three-Layer Hub-and-Spoke Modular Monolith Topology

## Context

`SCX` is built from scratch as a domain-agnostic knowledge compiler transforming heterogeneous corpora, structured clinical/financial records, and numerical series into formal ontologies (`Oxigraph` + `DuckDB`), reasoning models, Second Brain notes, and educational videos across independent domain installations (`X`).
Chaining sequential LLM passes (`Raw -> Summary -> Script -> Slides`) compounds factual drift across stages, couples pure Python epistemic logic to heavy native runtimes (`pyoxigraph`, `ortools`, `manim`, Chromium), and blocks standalone execution of the ontology engine on direct structured `ABox` records.

## Decision

> "We will structure `SCX` as a single-package **Modular Monolith** (`src/scx/<context>/`) organized as a **Three-Layer Hub-and-Spoke Knowledge Compiler** across **10 Bounded Contexts**, **2 Thin Exporters**, and a minimal **`shared_kernel`**, isolating optional heavy stacks via `pyproject.toml` extras (`[ontology]`, `[solver]`, `[video]`) and isolating each compiled domain `X` under `data/<x_id>/`, because this eliminates cross-pass semantic drift, preserves zero-friction refactoring during Wardley *Genesis*, and enforces clean Hexagonal boundaries via `import-linter`."

* **Layer 0 (Evidence, Compliance & Canonization):** `domain_profile`, `compliance`, `discovery`, `ingestion`, `taxonomy`.
* **Layer 1 (Immutable Epistemic Hub):** `synthesis` (`CanonicalLeaf` with `LeafDigests`) + standalone `EpistemicUnit` Published Language accepting both `TBox` claims and direct `ABox` records.
* **Layer 2 (Independent One-Way Spokes):** `ontology`, `reasoning`, `pedagogy`, `production`, plus thin exporters `pes_export` and `compendium_export`.

## Alternatives Considered

### Alternative A: Multi-Package `uv workspace` (`scx-epistemic`, `scx-ontology`, `scx-projections`) on Day 0
- **Pros:** Native per-wheel distribution from the start.
- **Cons:** Increases cross-package versioning and refactoring friction while `CanonicalLeaf` and `EpistemicUnit` contracts are still evolving in Wardley *Genesis*.
- **Why rejected:** Premature physical split; strict `import-linter` independence contracts inside a single Modular Monolith keep future extraction into a `uv workspace` trivial once Ports stabilize.

### Alternative B: Separate Microservices / Multi-Repo Topology
- **Pros:** Complete runtime and CI isolation per service.
- **Cons:** Multiplies CI pipelines, serialization overhead, and distributed failure modes for a local-first knowledge compiler.
- **Why rejected:** Violates KISS Gate and Team Topologies alignment for a single-architect Genesis system.

## Consequences

### Positive
- Eliminates multi-pass LLM drift: every Layer 2 Spoke projects strictly one-way from immutable Layer 1 `CanonicalLeaf` / `EpistemicUnit` artifacts.
- Enables `ontology` and `reasoning` to run standalone on structured `ABox` records (skipping `taxonomy` and `synthesis`) without installing `[video]` dependencies.
- Fast offline CI and `mutmut` mutation testing on Core contexts without mandatory containers.

### Negative
- Increases initial module count to 10 Bounded Contexts plus 2 thin exporters, requiring explicit `import-linter` boundary contracts and disciplined cross-context DTO/Port handoffs from Day 0.

### Neutral
- Thin exporters (`pes_export`, `compendium_export`) intentionally sit below the KISS Hexagonal Gate and are verified via deterministic output/snapshot tests rather than 3-layer ceremony.

---

## Domain Model & Data Classification

- **KISS Hexagonal Allocation:**
  - **Core Contexts (Full Hexagonal + Functional Core, 0 surviving mutants):** `domain_profile`, `taxonomy`, `synthesis`, `ontology`, `pedagogy`, `reasoning` (core domain/application).
  - **Supporting / ACL Contexts (Ports + ACLs, `<5%` infra mutants):** `compliance` (ACL/policy), `ingestion` (ACL over external formats), `discovery` (Supporting), `production` (Supporting — Outbound Media Adapters).
  - **Thin One-Way Exporters (Humble Projection, snapshot-tested):** `pes_export`, `compendium_export`.
- **Aggregates & Transaction Boundaries (`1 Aggregate = 1 Transaction`):** Each context owns distinct Aggregate Roots (`DomainProfile`, `SourceDocument`, `MeceDag`, `CanonicalLeaf`, `Storyboard IR`) referencing cross-context entities strictly by typed IDs/URIs or content digests (`LeafDigests`).
- **Persistence Authority Tiers (DDIA — 3-Tier Stratification):**
  - **Tier 1 — Primary System of Record (Git / Authoritative Filesystem, backup required):** `profiles/`, `packs/` (including human-curated `gazetteer` and `gold_pairs.jsonl`), `prompts/`, `raw/`, and the local `compliance` Forgettable Payloads vault.
  - **Tier 2 — Frozen Epistemic Artifacts (Retained & Content-Addressed):** Approved `CanonicalLeaf` snapshots (`LeafDigests`), versioned `SSSOM` alignment sets, and human quarantine resolutions; these enable strictly deterministic (Regime 1) downstream replay without re-running stochastic LLM passes.
  - **Tier 3 — Ephemeral Derived Projections (Disposable & Rebuildable per Domain `X` in `data/<x_id>/` under 3 Reproducibility Regimes — see `docs/GLOSSARY.md` & `docs/specs/tcb_debt.md`):** `SQLite WAL` (`FTS5` + vector chunks, checkpoints, `Quarantine Queue`), embedded `pyoxigraph` Named Graphs, derived `DuckDB`/`Parquet` tables, Obsidian notes, compendiums, and rendered MP4s. Deleting `data/<x_id>/` never affects any sibling domain `data/<y_id>/` and rebuilds deterministically from Tier 1 + Tier 2 snapshots.

## Cross-Context State Strategy

- **Zero Cross-Module Persistence Sharing:** Contexts never import sibling `domain` internals or `infrastructure` adapters; all inter-context data exchange traverses explicit Ports, minimal universal primitives in `shared_kernel` (`ContentHash`, `LeafDigests`, `DomainProfileId`, `SourceTier`, `ProvenanceTag`, `EventEnvelope`, minimal `QuarantineRecord`), or the scoped `epistemic_contracts` Published Language (`src/scx/contracts/epistemic/`: `EpistemicUnit`, `EpistemicStatus`, `SCX Core` enums), restricted via `import-linter` strictly to `ingestion`, `synthesis`, `ontology`, and `reasoning`.
- **Event & Coordination Model:** Within a single local run (Milestone 1), top-level application orchestration invokes context Use Cases sequentially across deterministic wave boundaries (`wave 0..K`) keyed by composite `IdempotencyKey`s; cross-context signals (such as PubMed retractions moving triples to `tombstones`) flow via typed `EventEnvelope` records without distributed 2PC locks.

## Compliance Gate
- [x] Single atomic decision verified via Orthogonality Cut Rule (macro topology & context boundaries isolated from ontological grammar, alignment, persistence, and LLM/security decisions)
- [x] All `gates.*` booleans explicitly declared; `ddia` and `cross_context` Annex sections complete
- [x] Hexagonal layers & `[ARCH_EXEC]` (`import-linter`) contracts mapped for all 10 Bounded Contexts, 2 thin exporters, and `shared_kernel`
- [x] Executable SDD & Classical TDD path clear for Phase 2 (`SPEC-0002`: `import-linter` boundary suite + `shared_kernel` core VOs)

## References
- Pre-YADR Working Group Minutes: [`006`](../minutes/006%20-%20scx-bounded-contexts-and-subgrill-decisions-guide.md), [`009`](../minutes/009%20-%20scx-bottom-up-ontology-core-grammar-and-sssom-alignment-guide.md)
- Related ADRs: [`ADR-0001`](ADR-0001-yadr-format-and-pre-yadr-minutes.md)
- C4 Architecture Diagrams: [`docs/architecture/c4-context-and-containers.md`](../architecture/c4-context-and-containers.md)
- Context Map: [`CONTEXT-MAP.md`](../../CONTEXT-MAP.md)
- Ubiquitous Language: [`docs/GLOSSARY.md`](../GLOSSARY.md)
