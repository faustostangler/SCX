# ADR-0001: Hexagonal Architecture, Bounded Contexts & PES Oracle Strategy

- **Status:** Proposed
- **Date:** 2026-12-23
- **Bounded Context:** Cross-cutting (System Topology)

## 1. Context

Summa Chrestorum X (SCX) is a domain-agnostic engine that transforms heterogeneous raw corpora into deep technical treatises (*Summas*) solely via declarative Domain Profiles (`X` = Refraction, Strabismus, Ontology, etc.).

SCX originated as a playground prototype inside PES and is being promoted into a greenfield, **build-to-learn** reference codebase. Two core forces shape its initial topology:

1. **Deterministic Spine vs. Non-Deterministic Inference:** Hybrid OCR triage, balanced taxonomy slicing, derivation/coverage validation, content-addressed caching, quota control, and textual/TTS hygiene auditing are strictly deterministic and must remain isolated from LLM SDKs, HTTP clients, filesystems, and external prompts.
2. **PES as Oracle, Not Copy-Paste Source:** Legacy PES code contains valuable domain discoveries and edge cases, but copying its implementation would import accidental coupling.

## 2. Decision

We will architect SCX as a **Modular Monolith following Hexagonal Architecture (Ports & Adapters) and Domain-Driven Design**, developed **Inside-Out (Domain-First)** via iterative **Walking Skeleton** vertical slices, using **PES strictly as a behavioral Oracle** (golden fixtures and invariants).

### Layering Rule

Dependencies point strictly inward toward the deterministic core:

```text
presentation ──► application ──► domain
infrastructure ──► application ──► domain
```

- `scx.domain`: Entities, Value Objects, Domain Services, Specifications, and Domain Events. Pure Python + `typing` (+ Pydantic V2 only if strictly confined to Value Object/Entity invariant validation — to be finalized per context). Zero I/O, zero config/env reads, zero SDKs.
- `scx.application`: Use Cases and abstract Port interfaces (`typing.Protocol` / `abc.ABC`). Orchestrates domain objects and ports without knowing concrete adapters.
- `scx.infrastructure`: Concrete Adapters (LLM providers, SHA-256 atomic cache, PromptCatalog loader, OCR engines, Telemetry) isolated behind Anti-Corruption Layers (ACLs).
- `scx.presentation`: Thin Humble Object entrypoints (Typer CLI) delegating all work to Application Use Cases.

### Initial Bounded Context Map

```mermaid
flowchart LR
    DP[domain_profile] -->|profile rules| ING[ingestion]
    DP -->|taxonomy schema| TAX[taxonomy]
    DP -->|editorial rules| ED[editorial]
    ING -->|normalized corpus| TAX
    TAX -->|taxonomy slices| SYN[synthesis]
    SYN -->|draft treatise| ED
```

| Bounded Context | Responsibility |
| :--- | :--- |
| `domain_profile` | Declarative definition of domain `X` (schema, rules, prompt bindings). |
| `ingestion` | Raw corpus intake, hybrid OCR triage, normalization. |
| `taxonomy` | Balanced taxonomy slicing, derivation & coverage validation. |
| `synthesis` | Epistemic gap filling, LLM inference orchestration, content-addressed cache, quota control. |
| `editorial` | Algorithmic textual and TTS hygiene auditing and narration script validation. |

### Cross-Context State Strategy

- **Boundary Rule:** Zero cross-context persistence read/write. Contexts communicate exclusively via Shared Kernel value objects (`ContentHash`, `DomainProfileId`) or explicit domain events / application orchestration.
- **Consistency Model:** Single-process modular monolith; within a context, operations are deterministic/transactional; across contexts, pipeline stages communicate via explicit immutable handoff artifacts/events.

## 3. Alternatives Considered

1. **Direct Port / Refactor of PES Codebase:**
   - *Pros:* Faster initial parity.
   - *Cons:* Preserves accidental coupling between deterministic logic and LLM/I/O code; defeats build-to-learn pedagogical goals.
   - *Rejected:* Violates clean-room domain modeling.
2. **Microservices from Day 0:**
   - *Pros:* Physical deployment isolation per stage.
   - *Cons:* Premature distributed-systems overhead (network serialization, brokers, orchestration) before domain boundaries stabilize.
   - *Rejected:* Modular Monolith gives clean boundaries with single-process KISS ergonomics.

## 4. Consequences

- **Positive:** Deterministic core is 100% testable in memory at millisecond speed; new domains `X` require zero engine code changes; adapters can be swapped without touching business rules.
- **Negative:** Requires upfront discipline in defining Ports, Fakes, and Contract Tests before writing concrete I/O adapters.
- **Neutral:** Initial vertical slice (`Tracer Bullet #1`) runs fully in-memory before any real LLM or filesystem adapter is introduced.
