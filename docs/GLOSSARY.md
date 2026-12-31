# SCX Ubiquitous Language Glossary

Canonical domain vocabulary enforced across code, tests, docstrings, and ADRs in Summa Chrestorum X (`SCX`).

## Core Compiler & Domain Scoping

**DomainProfile (`X`)**:
A declarative manifest in `profiles/` defining one isolated compilation target (`data/<x_id>/`) bounded by privacy/compliance regime, epistemic mode (`ABox` operational records vs. `TBox` literature), and cohesive `MECE` subject scope.
_Avoid_: Project config, tenant settings, folder config

**SCX Core**:
The closed universal upper grammar fixed inside the `SC` engine (`7` `BFO`-aligned disjoint root branches plus `4` fixed subclasses — `Agent`, `Claim`, `Measurement`, `NormativeRule` — `13` structural predicates including `supersededBy`, `EDTF` time, and `UCUM`/`ISO 4217` units) understood natively by all validation and reasoning modules.
_Avoid_: Mega-ontology, generic metadata, domain ontology

**OntologyPack**:
A modular, declarative disciplinary bundle in `packs/<pack_id>/` loaded exclusively behind `OntologyPackPort`, containing domain subclasses/subproperties (`rdfs:subClassOf` / `rdfs:subPropertyOf` of `SCX Core`), Pydantic V2 `EpistemicFrame` schemas, `SHACL` shapes, and pointers to local `SQLite` catalogs, using the standardized `scx:<Class>` and `<pack>:<Term>` URI format.
_Avoid_: Plugin script, hardcoded vertical, ontology monolith

## Layer 0 & Layer 1 Epistemic Artifacts

**SourceDocument**:
A deduplicated, structurally parsed input artifact (PDF, `JATS` XML, clinical record, legal norm, `XBRL` filing) stamped with `SourceTier` and intra-tier evidence weight.
_Avoid_: Raw file, text blob

**EpistemicFrame**:
A typed Pydantic V2 extraction schema supplied by an `OntologyPack` (such as `PICOT`, `SOAP`, `DRE`, `Norma`) selected by `FrameRouter` to extract structured fields from a `SourceDocument`.
_Avoid_: Prompt template, free-form JSON

**AttributeTree**:
The populated per-document structured digest combining the common provenance header with one filled `EpistemicFrame` instance.
_Avoid_: Summary text, document metadata

**MECE-DAG**:
A dual-edge canonical curriculum structure $G = (V, E_{\text{part}} \cup E_{\text{prereq}})$ produced iteratively across waves `0..K` until novelty/evidence saturation, designed to build a non-overlapping summary tree sequenced by knowledge prerequisites:
* **MECE Editorial Partition Tree ($T = (V, E_{\text{part}})$, edge `parent_of`):** A primary, independent rooted arborescence where every `CanonicalLeaf` has exact structural `in-degree = 1` in $E_{\text{part}}$ and the children of each node partition their parent's scope without overlap, guaranteeing **Mutual Exclusivity** (zero editorial duplication across chapters) and **Collective Exhaustiveness** over the `DomainProfile` scope.
* **Prerequisite DAG ($D = (V, E_{\text{prereq}})$, edges `prerequisite_of` / `depends_on`):** A strictly acyclic precedence layer overlaid on the same vertices $V$, allowing cross-branch prerequisite dependencies without breaking the MECE partition (constrained so no editorial ancestor in $T$ depends on one of its own descendants in $D$).
* **Didactic Linearization:** Compendium assembly and video sequencing emit a valid topological ordering of $D$ (e.g., Kahn's algorithm constrained by tree cohesion in $T$), ensuring no concept is introduced before its foundational prerequisites.
* **Three Independently Verified Properties:** (1) *Structural integrity* (`in-degree = 1` in $E_{\text{part}}$, acyclicity in $E_{\text{prereq}}$), (2) *Semantic exclusivity* (audited via Gate 1 overlap `< 0.85` across sibling leaves), and (3) *Operational coverage* (novelty saturation across waves `0..K` paired with explicit `OpenGap`s, rather than claiming absolute mathematical exhaustiveness).
_Avoid_: Unconstrained multi-parent taxonomy, flat tag list, arbitrary table of contents

**CanonicalLeaf**:
The immutable, content-addressed intermediate representation (`LeafDigests`) of one `MECE-DAG` topic, coupling verified citation-grounded prose with `AtomicClaim`s while isolating `OpenGap`s.
_Avoid_: Draft chapter, LLM summary

**EpistemicUnit**:
The standalone scoped Published Language record (`src/scx/contracts/epistemic/`, outside `shared_kernel`) implementing the **`Evidence Contract`**. Carries an explicit logical classification (`TBOX_AXIOM` vs. `ABOX_ASSERTION`, decoupled from pipeline origin), **three strictly separated trust dimensions** (`source_tier`/`intra_tier_weight`, `extraction_confidence`, and `epistemic_status` — never collapsed into a single universal score), sub-document `EvidenceLocator` + `DerivationMethod` provenance, three temporal dimensions (`occurredDuring`, `publishedAt`, `ingestedAt`), and domain-specific qualifiers validated by the active `OntologyPack` + `SHACL`.
_Avoid_: Raw triple, unverified sentence, global shared-kernel bloat, equating `synthesis` blindly with `TBox`, single universal trust score

**Epistemic Non-Inflation Invariant**:
Structural law enforced across `SCX` stating that no transformation (extraction, `SHACL` validation, `OWL 2 RL` inference, or synthesis) may elevate the `SupportLevel` of a claim without independent evidence or explicit human review. To avoid forcing `CONTESTED` into a linear trust scale, epistemic state uses **two orthogonal axes**:
* **`SupportLevel` (monotonic):** `ALLEGED < DOCUMENTED < VERIFIED` — within a **single proof** (conjunction), inferred triples inherit the `MIN` (*weakest-link*) across premises; across **multiple independent proofs** (disjunction), the `MAX` proof level prevails.
* **`ConflictState` (orthogonal):** `UNCONTESTED | CONTESTED` — governed by the `Conflict Ledger` and propagated via `OR` when any premise of the winning proof is contested.
All promotions execute via deterministic domain state-machine rules, with each `OntologyPack` defining operationally what `VERIFIED` means (distinguishing documentary existence `DOCUMENTED` from factual substantiation `VERIFIED`).
_Avoid_: Letting an LLM freely assign `VERIFIED`, treating valid `SHACL`/`OWL` syntax as factual proof, linearizing `ALLEGED < CONTESTED < VERIFIED`

**DomainExecutionContext & RunManifest**:
Immutable per-run execution boundary (`domain_profile_id`, `profile_version`, `ontology_pack_ids`, `pack_versions`, `storage_namespace`, `privacy_policy`, `run_manifest_id`) enforcing profile, pack, storage (`data/<x_id>/`), and privacy isolation across sequential domain runs (verified via the *Environment Switch Test*), paired with a first-class **`RunManifest`** JSON recording exact `model_id`/version, parameters, prompt hashes, `uv.lock`, retrieved chunk hashes, and `CRAG` external snapshots from the first vertical slice onward.
_Avoid_: Ambient mutable global state across domain runs, unrecorded stochastic runs

**Transversal Contracts (`Evidence`, `Extraction Quality`, `Privacy Release`)**:
Three lightweight cross-cutting contracts separating universal engine mechanisms (`src/scx/`) from domain policies (`DomainProfile` + `OntologyPack`) without adding new Bounded Contexts or bloating `shared_kernel`:
* **Evidence Contract (`src/scx/contracts/epistemic/`):** Sub-document `EvidenceLocator`, typed `DerivationMethod`, 3 separated trust dimensions, Epistemic Non-Inflation Invariant, and deterministic status promotion.
* **Extraction Quality Contract (`packs/<pack_id>/` + `SHACL`):** Required per-class qualifiers (`Laterality` with `UNKNOWN`/`NOT_APPLICABLE`, `AssertionStatus`, causal `relation_strength`, 3-role attribution `attributed_to`/`reported_by`/`subject`, `currency`/`scale`), `(raw_surface_text, normalized_value)` pairs, selective abstention, and risk-prioritized `Quarantine Queue` triage.
* **Privacy Release Contract (`src/scx/compliance/` + `DomainProfile`):** Three privacy zones (Identifiable, Pseudonymized [still PHI under LGPD], Exportable Knowledge), per-`DomainProfile` HMAC tokens, purpose-based input minimization, full-surface `contains_phi=True` blocking (LLM, remote `Langfuse`, remote embeddings, raw logs, and blocking `case_records` in exporters), plus M2 external export gates (`k-anonymity`/DP/adversarial tests) strictly for Zone 2 → Zone 3 release.
_Avoid_: Adding three new subsystems, conflating pseudonymization with anonymization

**Reproducibility Regimes (3-Tier Determinism)**:
The formal stratification of transformation guarantees in `SCX`:
* **Regime 1 (Strictly Deterministic, bit-for-bit):** `SHA-256` over `UTF-8 NFKC`, `LeafDigests`, native structural parsers (`JATS`/`XBRL`), deterministic negation/laterality scope, `SQLite` transitive closure, `SHACL` (`rudof`), `OWL 2 RL` (`reasonable`), `DuckDB` algebraic checks, fixed-seed `Z3`/`CP-SAT`, and downstream projections (`pes_export`, `compendium_export`) from frozen `CanonicalLeaf`s.
* **Regime 2 (Version- & Seed-Reproducible):** `RAPTOR` (`UMAP` + `GMM`), `rustworkx` (`Leiden`/`PageRank`), `MinHash`/`SimHash`, and `Splink`/`SSSOM` calibration (reproducible given pinned library versions, `random_seed`, `gold_pairs.jsonl`, and `mapping_set_version`).
* **Regime 3 (Post-Validated Stochastic Generation Frozen by Hash):** LLM calls (`FrameRouter` fallback, `KET-RAG`, `STORM`/`CRAG`, `CanonicalLeaf` drafting, `SSSOM` gray-zone arbiter). Generation is probabilistic; engineering control rests on strict acceptance gates (Pydantic V2, Gate 1, `SHACL`, `Langfuse` `EVAL-NNN` rubrics) and deterministic downstream replay from frozen `CanonicalLeaf` + `LeafDigests` + versioned `SSSOM` snapshots.
_Avoid_: Claiming blanket end-to-end determinism over LLM passes

## Bottom-Up Ontology & Alignment

**Step 1 Consolidated Concept**:
A local domain concept inside `X` unified via `RapidFuzz` + `Splink`, preserving local surface synonyms (`alt_labels`) and typed at extraction under one `SCX Core` upper class.
_Avoid_: Unclassified entity mention, raw keyword

**Reference Catalog**:
A local `SQLite`/`DuckDB` lookup index with precomputed transitive hierarchy closure (`SNOMED CT`, `LOINC`, `IFRS/XBRL`, `Wikidata`) queried during Step 2 alignment outside the `OWL 2 RL` reasoner.
_Avoid_: Heavy imported OWL file, unstructured dictionary

**SSSOM Alignment**:
A versioned, calibrated Step 2 mapping (`skos:exactMatch`, `skos:broadMatch`, `skos:closeMatch`) linking a consolidated local concept to a `Reference Catalog` identifier above a validated confidence threshold (calibrated via `gold_pairs.jsonl`).
_Avoid_: Transitive `owl:sameAs`, uncalibrated string match

**Conflict Ledger**:
The bitemporal resolution log maintained by `taxonomy` / `ontology` across two independent clocks:
* **`valid_time` (`validFrom` / `validUntil` via `EDTF`):** Governs real-world precedence; non-overlapping temporal validity chains link via `scx:supersededBy` without false conflict, while overlapping divergent claims trigger explicit conflict resolution ranked by `SourceTier` and `intra_tier_weight` (marking unresolved divergence as `CONTESTED`).
* **`transaction_time` (`ingestedAt` and `retractedAt` in `tombstones`):** Governs point-in-time auditability and historical reconstruction (*"what did `SCX` know on date T?"*) without silent deletion.
_Avoid_: Silent overwrite, single-timestamp conflict table

**QuarantineRecord**:
A structured failure receipt holding an artifact or ambiguous candidate rejected by Gate 1..4, `SHACL`, or Step 2 alignment calibration without halting valid items in the batch.
_Avoid_: Silent drop, warning log

## Flagged Ambiguities

* **"Upper Ontology"**: Never conflate formal structural categories with domain vocabulary identity. In `SCX`, **`SCX Core`** provides universal formal categories (`Condition`, `Process`, `Measurement`), whereas **`Reference Catalog`** + **`SSSOM Alignment`** provide cross-corpus concept identity (`snomed:193570009` for Cataract).
* **"Same Entity / Concept"**: Never model cross-source equivalence with `owl:sameAs` (which triggers transitive *Chinese Whispers* corruption). Use `RapidFuzz` + `Splink` clustering in Step 1 and graded `SSSOM` predicates (`exactMatch` / `broadMatch` / `closeMatch`) in Step 2.
* **"MECE-DAG"**: Never allow multiple `parent_of` edges on a `CanonicalLeaf`. Exclusivity holds strictly on the **MECE Editorial Partition Tree** ($E_{\text{part}}$), whereas multiple incoming edges exist strictly on the **Prerequisite DAG** ($E_{\text{prereq}}$) for sequential knowledge ordering; general ontological inheritance in `Oxigraph` (`OWL 2 RL`) remains unconstrained by MECE.

## Example Dialogue (Developer ↔ Domain Architect)

* **Developer**: "Should `ontology` or `reasoning` branch on `ophth:contraindicates` vs. `acct:controlsEquity` in Python?"
* **Architect**: "Never in Python: each `OntologyPack` loads through `OntologyPackPort` and declares `rdfs:subPropertyOf` to `SCX Core` (`scx:influences` or `scx:hasParticipant`), so `OWL 2 RL` materializes the `scx:*` edge for generic `SC` algorithms while keeping `<pack>:<Term>` available for local domain queries."
