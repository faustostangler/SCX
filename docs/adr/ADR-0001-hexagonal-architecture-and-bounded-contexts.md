# ADR-0001: Hexagonal Architecture, Bounded Contexts & PES Oracle Strategy

**Status:** Accepted
**Date:** 2026-12-23
**Decision Makers:** Lead Architect (Fausto Stangler), Principal Architect Agent
**Bounded Context & Subdomain Tier:** Cross-Cutting System Topology — Core (`domain_profile`, `taxonomy`, `synthesis`, `editorial`: Wardley Genesis/Custom) + Supporting (`ingestion`: Wardley Custom/Product)
**KISS Hexagonal Gate:** Full Hexagonal + Functional Core *(4/5 criteria met: complex deterministic rules, long-lived build-to-learn reference, evolving external LLM/OCR/storage infra, strict testability & reproducibility)*

## Context

Summa Chrestorum X (SCX) is a domain-agnostic engine that produces deep technical treatises (*Summas*, e.g., SCRef, SCEst, SCOnt) from heterogeneous raw corpora solely via declarative **Domain Profiles**, without altering engine code.

SCX originated as a playground prototype inside PES and is being promoted into a greenfield, **build-to-learn** reference codebase where the ADR history acts as the architectural textbook. Three forces govern the initial topology:

1. **Deterministic Spine vs. Non-Deterministic Inference:** Hybrid OCR triage, balanced taxonomy slicing, derivation and coverage validation, content-addressed cryptographic caching, quota control, and algorithmic textual/TTS hygiene auditing are strictly deterministic and must remain completely decoupled from LLM SDKs, HTTP clients, filesystems, and versioned prompt files.
2. **PES as Behavioral Oracle, Not Copy-Paste Source:** Legacy PES code encodes valuable domain invariants and edge cases, but copying implementation code would import accidental coupling.
3. **Cognitive Load & Evolutionary Modularity:** The system must maintain clean Bounded Context seams without premature microservices overhead.

Canonical vocabulary and Context Map relationships are tracked in [CONTEXT-MAP.md](../../CONTEXT-MAP.md) and [docs/GLOSSARY.md](../GLOSSARY.md).

## Decision

> "We will architect SCX as an Evolutionary Modular Monolith structured by Hexagonal Architecture (Ports & Adapters), Tactical/Strategic DDD, and Functional Core / Mutable Shell — built Inside-Out via iterative Walking Skeleton vertical slices with PES strictly as a behavioral Oracle — because this maximizes deterministic testability, domain-agnostic extensibility, and architectural clarity."

### Layering Rule (Inward Dependency Direction)

```text
presentation   ──► application ──► domain
infrastructure ──► application ──► domain
```

- `scx.domain` (**Functional Core**): Frozen Value Objects, rich Entities/Aggregates (`1 Aggregate = 1 Transaction`), Domain Services, Specifications, Domain Events, and Typed Error Algebra (`Result[T, E]`). Pure Python + `typing` (+ Pydantic V2 strictly for invariant validation where justified). Zero I/O, zero config/env reads, zero external SDKs.
- `scx.application` (**Mutable Shell**): Thin Use Cases, Unit of Work boundaries, and abstract Port interfaces (`typing.Protocol` / `abc.ABC`) accepting and returning domain/DTO types only.
- `scx.infrastructure`: Concrete Adapters (LLM providers, SHA-256 atomic cache, PromptCatalog loader, OCR engines, Telemetry) isolated behind Anti-Corruption Layers (ACLs).
- `scx.presentation`: Thin Humble Object entrypoints (Typer + Rich CLI) delegating all orchestration to Application Use Cases.

### Bounded Context Map (C4 / Context Topology)

```mermaid
flowchart LR
    DP["domain_profile\n(Core · OHS/Published Language)"]
    ING["ingestion\n(Supporting · Customer-Supplier)"]
    TAX["taxonomy\n(Core · Customer-Supplier)"]
    SYN["synthesis\n(Core · ACL over LLM Infra)"]
    ED["editorial\n(Core · Customer-Supplier)"]

    DP -->|"Published Language: DomainProfile"| ING
    DP -->|"Published Language: TaxonomySchema"| TAX
    DP -->|"Published Language: EditorialRules"| ED
    ING -->|"Normalized Corpus Artifact"| TAX
    TAX -->|"Balanced TaxonomySlice"| SYN
    SYN -->|"Draft Treatise Artifact"| ED
```

| Bounded Context | Subdomain Tier | Context Map Relationship | Responsibility |
| :--- | :--- | :--- | :--- |
| `domain_profile` | Core (Custom) | Open Host Service / Published Language | Declarative definition of domain `X` (schema, rules, prompt bindings). |
| `ingestion` | Supporting (Custom/Product) | Downstream of `domain_profile` (Conformist); Upstream of `taxonomy` | Raw corpus intake, hybrid OCR triage, normalization. |
| `taxonomy` | Core (Genesis/Custom) | Downstream of `domain_profile` & `ingestion`; Upstream of `synthesis` | Balanced taxonomy slicing, derivation & coverage validation. |
| `synthesis` | Core (Genesis/Custom) | Downstream of `taxonomy`; ACL over external LLM/Cache/Quota adapters | Epistemic gap filling, LLM inference orchestration, content-addressed cache, quota control. |
| `editorial` | Core (Custom) | Downstream of `domain_profile` & `synthesis` | Algorithmic textual and TTS hygiene auditing and narration script validation. |

## Consequences

### Positive
- Deterministic core runs 100% in memory at millisecond speed with zero external dependencies and 0 surviving mutants.
- New domains `X` (SCRef, SCEst, SCOnt) require only a declarative Domain Profile — zero engine code changes.
- Shared Port Contract Tests prove Liskov substitutability between `InMemory` Fakes and real Infrastructure Adapters.

### Negative
- Higher upfront ceremony per vertical slice (ADR, Executable Spec, Ports, CQS Test Doubles, Contract Tests) compared to script-first coding.
- Requires active discipline to prevent anemic domain models and cross-context leakage.

### Neutral
- Tracer Bullet #1 (`DomainProfile` + `ContentHash` + `TaxonomySlice`) runs entirely in memory before real I/O adapters are introduced in Step 3.

## Alternatives Considered

### Alternative A: Direct Port / Refactor of Legacy PES Codebase
- **Pros:** Faster initial feature parity with existing playground scripts.
- **Cons:** Imports accidental coupling between deterministic logic, prompt strings, and LLM/filesystem I/O; undermines build-to-learn pedagogy.
- **Why rejected:** Violates clean-room domain modeling; PES delivers higher value as a golden-fixture Oracle.

### Alternative B: Microservices per Pipeline Stage from Day 0
- **Pros:** Physical process isolation between ingestion, taxonomy, synthesis, and editorial stages.
- **Cons:** Premature distributed-systems overhead (network serialization, brokers, deployment orchestration) before domain boundaries stabilize.
- **Why rejected:** Modular Monolith with automated `import-linter` boundaries gives microservices-ready seams at single-process KISS cost.

## Domain Model & Data Classification

- **Aggregates & Invariants:** `1 Aggregate = 1 Transaction` (<10 entities, cross-aggregate references by Value Object ID only). Frozen Value Objects forbid Primitive Obsession (`ContentHash`, `DomainProfileId`, `SliceId`). Entities enforce all invariants at construction; business failures use Typed Error Algebra (`Result[T, E]` / domain error unions).
- **System of Record vs. Derived Data (DDIA):**
  - *System of Record (Authoritative Inputs):* Declarative Domain Profiles (`profiles/`), versioned Prompt Catalog (`prompts/`), and immutable Raw Corpus files.
  - *Derived Data (Deterministic, Rebuildable):* OCR triage outputs, balanced Taxonomy Slices, SHA-256 content-addressed inference cache (`.cache/scx`), synthesized Summa drafts, and TTS narration scripts. All derived artifacts are deterministically reproducible from Systems of Record + ContentHash.
- **CQRS / Event Sourcing:** Not adopted in Step 0–2 (opt-in only if future scale or audit requirements justify complexity).

## Cross-Context State Strategy

- **Boundary Violations Check:** Zero direct cross-context persistence reads/writes or internal module imports. Violations are blocked mechanically by `import-linter` and AST fitness tests.
- **Event Segregation:** Internal synchronous **Domain Events** stay strictly within a single Bounded Context. Cross-context handoffs use immutable Shared Kernel Value Objects (`ContentHash`, `DomainProfileId`) or explicit versioned **Integration Events** wrapped in an **Event Envelope** (`event_id`, `event_type`, `schema_version`, `occurred_at`, `trace_id`, `idempotency_key`, `payload`) if distributed execution is later introduced.
- **Consistency Model:** Single-process modular monolith; strong consistency applies strictly inside one Aggregate/Context; pipeline stages across contexts transition via immutable handoff artifacts (eventual/stage-wise consistency with idempotent replay keyed by `ContentHash`).
- **Saga & Failure Modes:** Pipeline stage failures halt safely without corrupting upstream immutable artifacts; idempotent re-execution resumes from the last cached `ContentHash` checkpoint.

## Resilience, SRE & Capacity

- **Resilience Quad (enforced on Step 3 outbound adapters):**
  - *Idempotency Keys:* Derived deterministically from `ContentHash` (input + prompt version + model config).
  - *Circuit Breaker:* Protects external LLM/OCR APIs (`Closed → Open → Half-Open` on HTTP 429/503/timeouts).
  - *Bulkhead:* Per-domain/provider quota pools and concurrency semaphores preventing runaway token spend.
  - *Backpressure:* Bounded execution queues with fail-fast rejection on quota exhaustion.
- **SLO Bucket & Error Budget:** `LOW` (batch/CLI treatise generation engine; target ≥ 99.0% successful stage completion on valid corpora; reproducibility invariant = 100% deterministic for identical `ContentHash`).
- **NALSD Capacity Sketch:** Single-node local/CI execution in Phase 1; memory bounded by `TaxonomySlice` size limits; disk cache bounded by content-addressed SHA-256 store.

## Security, Privacy & Threat Modeling (TMaC)

- **Trust Boundaries (`STRIDE` + `LINDDUN`):** Untrusted Raw Corpus documents (prompt-injection & malformed-file boundary at `ingestion`), external LLM APIs (data egress & untrusted output boundary at `synthesis`), and filesystem cache/profile loaders (path-traversal boundary). Versioned TMaC models (`docs/security/`) will be added when concrete I/O adapters are introduced in Step 3.
- **Zero Trust & Crypto Agility:** Secrets isolated strictly in `.env` (never committed, validated fail-fast via `pydantic-settings`). No PII expected in technical treatises; Sentry/telemetry adapters must redact sensitive payloads by default. `ContentHash` uses SHA-256 behind a domain Value Object so hash algorithm migration remains localized.

## Regime A Formal Verification

- **Model Scope:** `N/A (not Regime A)` for Step 0–2 single-process deterministic pipeline. Re-evaluate lightweight `Quint` / `Alloy 6` modeling if distributed multi-worker Saga orchestration or concurrent cache compaction is introduced later.

## Langfuse & Agentic Security Strategy

- **Scope for ADR-0001:** No LLM adapter is implemented in Step 0–2 (Step 1–2 run with in-memory deterministic Fakes). Any Step 3 ADR introducing an LLM adapter MUST include a complete Langfuse Ingestion Strategy, frozen `docs/specs/EVAL-NNN-*.md` Eval Matrix, and OWASP Agentic Least Agency controls (schema-validated handoffs, delegation circuit breakers) before approval.

## Compliance Gate

- [x] Hexagonal layers & `[ARCH_EXEC]` (`import-linter` + AST tests) boundary rules defined and enforced
- [x] Zero framework/ORM dependencies in Domain; zero Primitive Obsession; valid at construction mandated
- [x] Executable SDD & Classical TDD strategy defined (Output-Based > State-Based, `Hypothesis`, Shared Port Contracts)
- [x] Observability plan aligned (TelemetryPort in Step 2; structlog/Loki low-cardinality + OTel/Tempo + Langfuse in Step 3–4)
- [x] TMaC / LGPD / Supply-Chain (`trivy` + SBOM + OpenVEX) scope defined

## References

- Related ADRs: [ADR-0002](ADR-0002-quality-gate-and-fitness-functions.md)
- Context Map & Vocabulary: [CONTEXT-MAP.md](../../CONTEXT-MAP.md), [docs/GLOSSARY.md](../GLOSSARY.md)
- C4 / Context Diagram: Embedded Mermaid diagram above (expandable to `docs/architecture/` as topology grows)
- KBB Reference: `kbb/technology_stack_reference.md`
