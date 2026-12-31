---
id: ADR-0001
title: "YADR Format and Pre-YADR Working Group Minutes Governance"
status: Accepted
date: 2026-12-30
decision_makers:
  - "Fausto Stangler (Lead Architect)"
  - "Antigravity (Principal Socio-Technical Architect)"
context: "cross-cutting"
subdomain_tier: governance
kiss_tier: governance
gates:
  ddia: false          # Meta-governance decision; introduces no runtime domain stores or aggregates
  cross_context: false # Governs documentation workflow; introduces no cross-context runtime state or events
  sre: false           # No runtime I/O adapters, SLO buckets, or operational workloads
  tmac: false          # No new trust boundaries, secrets, or PII/LGPD processing surfaces
  formal: false        # No distributed protocols or state machines requiring Regime A modeling
  llm: false           # Governs human/agent authoring workflow; introduces no runtime SCX LLM calls
supersedes: []
related:
  - ADR-0002
pre_yadr_minutes:
  - "002"
  - "005"
  - "011"
---

# ADR-0001: YADR Format and Pre-YADR Working Group Minutes Governance

## Context

`SCX` is developed under a **build-to-learn** Architectural Knowledge Management (AKM) workflow where deep conceptual exploration, grilling, and trade-off reconciliation happen iteratively in **Working Group Minutes** under `docs/minutes/` (`001`..`011+`) before freezing architectural decisions.
Without an explicit lineage contract linking upstream Working Group Minutes to formal Architecture Decision Records (`docs/adr/`), future sessions and AI agents risk drafting YADRs that ignore already reconciled debates, reintroduce superseded assumptions, or lose traceability between exploratory learning and frozen engineering contracts.

## Decision

> "We will record every significant architectural decision in `SCX` using the single-file **YADR** (*Yet Another Layered ADR*) format with a recommended `pre_yadr_minutes` field in Layer 0 YAML frontmatter and mirrored links in `## References`, establishing `docs/minutes/` as the authoritative pre-YADR discovery layer documented across `docs/adr/README.md`, `README.md`, and `.agents/rules/pre-yadr-minutes.md`, because this preserves lossless traceability from build-to-learn exploration to frozen decisions without duplicating prose inside ADRs."

* **Layer 0 (`pre_yadr_minutes`, recommended):** Lists the numeric IDs of upstream Working Group Minutes in `docs/minutes/` consulted prior to freezing the YADR when applicable, or leave `[]`.
* **Authoritative Index (`docs/adr/README.md`):** Maps every accepted and planned YADR to its upstream `Pre-YADR Minutes`.
* **Agent Guidance (`.agents/rules/pre-yadr-minutes.md`):** Recommends that every agent session read the mapped Working Group Minutes before drafting, editing, or superseding any YADR.

## Alternatives Considered

### Alternative A: Keep Working Group Minutes Unlinked Outside Formal ADR Governance
- **Pros:** Zero frontmatter maintenance overhead.
- **Cons:** Causes silent drift between reconciled minutes (`007`..`011`) and new YADRs across stateless agent conversations.
- **Why rejected:** Breaks build-to-learn continuity and forces repeated re-litigation of settled trade-offs.

### Alternative B: Inline Full Didactic Explanations Directly Inside Each YADR
- **Pros:** Self-contained ADR files with no external minutes references.
- **Cons:** Bloats Layer 1 far beyond the `<= 60` lines MADR readability target and mixes exploratory analogies with normative engineering contracts.
- **Why rejected:** Violates YADR conciseness and separates human-first reviewability from deep study material.

## Consequences

### Positive
- Preserves crisp, reviewable YADRs while keeping full didactic rationale and resolved doubts one click away.
- Prevents future AI agent sessions from contradicting settled pre-YADR reconciliations.
- Establishes `ADR-0001` as the canonical meta-governance anchor, shifting the macro topology record to `ADR-0002`.

### Negative
- Decisions recorded directly in a YADR without prior debate in Working Group Minutes may be less thoroughly stress-tested and carry weaker trade-off analysis.

### Neutral
- Working Group Minutes in `docs/minutes/` remain non-normative exploratory inputs; once an ADR reaches `Accepted`, the YADR itself is the binding engineering contract.

---

## Compliance Gate
- [x] Single atomic decision verified via Orthogonality Cut Rule (meta-governance isolated from runtime topology and domain modeling)
- [x] All `gates.*` booleans explicitly declared with inline rationale
- [x] Pre-YADR rule documented in `docs/adr/README.md`, `README.md`, `.agents/rules/pre-yadr-minutes.md`, and the canonical YADR template (`ADR-FORMAT.md`)

## References
- Pre-YADR Working Group Minutes: [`002`](../minutes/002%20-%20scx-architecture-gates-and-concepts-guide.md), [`005`](../minutes/005%20-%20scx-neuro-symbolic-foundations-and-formal-rules-guide.md), [`011`](../minutes/011%20-%20scx-semantic-layer-consolidation-and-yadr-blueprint-guide.md)
- Related ADRs: [`ADR-0002`](ADR-0002-hub-and-spoke-modular-monolith.md)
- ADR Index: [`docs/adr/README.md`](README.md)
- Workspace Rule: [`.agents/rules/pre-yadr-minutes.md`](../../.agents/rules/pre-yadr-minutes.md)
