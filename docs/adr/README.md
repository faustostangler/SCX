# Architecture Decision Records (ADR) — SCX Textbook

Every significant architectural decision in Summa Chrestorum X (`SCX`) is recorded here in **YADR** format (`Layer 0` gate frontmatter + `Layer 1` concise MADR core + `Layer 2` conditional technical contract annex) **before** implementation, following [`ADR-0001`](ADR-0001-yadr-format-and-pre-yadr-minutes.md).

## Pre-YADR Working Group Minutes Rule

* All exploratory grilling, conceptual synthesis, and trade-off reconciliations live in [`docs/minutes/`](../minutes/) (**Working Group Minutes**) as **pre-YADR references**.
* Before drafting or modifying any YADR, consult its mapped Working Group Minutes when available; it is recommended to list their IDs in the Layer 0 YAML field `pre_yadr_minutes: [...]` and mirror clickable links in `## References`.

## ADR Index

| ADR | Title | Status | Pre-YADR Minutes | Scope |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-0001](ADR-0001-yadr-format-and-pre-yadr-minutes.md) | YADR Format and Pre-YADR Working Group Minutes Governance | `Accepted` | `002`, `005`, `011` | Meta-governance for YADR authorship and `pre_yadr_minutes` lineage |
| [ADR-0002](ADR-0002-hub-and-spoke-modular-monolith.md) | Three-Layer Hub-and-Spoke Modular Monolith Topology | `Accepted` | `006`, `009` | Cross-cutting topology & 10 Bounded Contexts |
| `ADR-0003` | `SCX Core` Grammar, `OntologyPack` Extension, `Evidence Contract` & Storage Boundary | `Planned` | `007`, `008`, `009`, `011`, `012`, `013` | 7+4 BFO-aligned classes, 13 predicates, `epistemic_contracts`, Named Graphs, `Oxigraph` vs `DuckDB` |
| `ADR-0004` | Semantic Ingestion, `Extraction Quality Contract` & `SSSOM` Alignment | `Planned` | `007`, `008`, `009`, `010`, `011`, `012`, `013` | `AttributeTree`, `AssertionStatus`/`Laterality`, 4-state clinical queries, `Blocking`/`Splink`, `SSSOM` |
| `ADR-0005` | Formal Verification (`SHACL` + `OWL 2 RL`), Active Learning & M1/M2 Scope | `Planned` | `008`, `009`, `010`, `011`, `012`, `013` | `gates.formal`: `SHACL` CWA gate, `OWL 2 RL` weakest-link, deterministic status promotion, `tcb_debt.md` |
| `ADR-0006` | Compliance, LGPD & `Privacy Release Contract` | `Planned` | `008`, `013` | `gates.tmac`: 3 Privacy Zones, Forgettable Payloads, per-profile HMAC tokens, fail-closed PHI surface |
| `ADR-0007` | LLM Gateway (`LlmPort`), `Langfuse` Telemetry, `EVAL-NNN` Rubrics & OWASP Agentic | `Planned` | `008`, `013`, `014` | `gates.llm`: `google-genai`, local `Ollama`/`vLLM` under PHI guard, Resilience Quad, `LocalJsonlAdapter`, Plan vs Execute |
| `ADR-0008` | Local Persistence (`SQLite WAL` + `FTS5` + `sqlite-vec`), Wave Orchestration & `RunManifest` | `Planned` | `006`, `008`, `013`, `014` | `gates.sre`: `CorpusRetrieverPort`, `CheckpointStorePort`, `WorkflowRunnerPort` (`Typer` M1 → `Temporal` M2), `RunManifest` |
| `ADR-0009` | Iterative Taxonomy (`MECE-DAG` Dual-Edge, `KET-RAG`, `RAPTOR` & Bitemporal `Conflict Ledger`) | `Planned` | `003`, `006`, `007`, `008`, `011`, `012`, `013` | `taxonomy`: MECE Editorial Partition Tree (`in-degree = 1`), Prerequisite DAG (Kahn), `Conflict Ledger`, incremental `RAPTOR`/`KET-RAG` |
| `ADR-0010` | Epistemic Synthesis (`STORM + CRAG`, Gate 1, `CanonicalLeaf` & `OpenGap`) | `Planned` | `003`, `006`, `008`, `013`, `014` | `gates.llm` (`synthesis`): `CanonicalLeaf` + `LeafDigests`, Gate 1 entailment & overlap `< 0.85`, `OpenGap` isolation, `EVAL-0010` |
| `ADR-0011` | Reasoning Spoke (`SPARQL` + `rustworkx`, Quantitative `DuckDB` `DRE`, `AMIE 3`/`FCA` & `Z3`/`CP-SAT`) | `Planned` | `005`, `006`, `007`, `009`, `011`, `013` | `reasoning`: multi-hop traversal, cycle detection, `Oxigraph` + `DuckDB` algebraic validation, symbolic mining & constraint solver |
| `ADR-0012` | External Discovery (`ScholarlySearchPort`, Two-Level Screening, Citation Snowballing & Retractions) | `Planned` | `003`, `006`, `008` | `discovery`: PubMed/OpenAlex API & local mirror, quota bulkheads, SSRF guard, `CRAG` `EXTERNAL_FETCH`, retraction triggers |
