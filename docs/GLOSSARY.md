# SCX Ubiquitous Language Glossary

Single Source of Truth (SSOT) for domain vocabulary across Summa Chrestorum X (SCX).
All code identifiers, tests, ADRs, and documentation MUST use these exact terms.

| Term | Bounded Context | Definition |
| :--- | :--- | :--- |
| **Summa** | Shared Kernel | Deep, structured technical treatise produced by SCX for a specific domain `X` (e.g., SCRef for Refraction, SCEst for Strabismus, SCOnt for Ontology). |
| **Domain Profile** | `domain_profile` | Declarative external specification defining domain `X` (taxonomy schema, editorial rules, prompt bindings, validation thresholds) without modifying engine code. |
| **Raw Corpus** | `ingestion` | Heterogeneous set of unprocessed source documents (PDFs, scans, markdown, notes) feeding the pipeline. |
| **OCR Triage** | `ingestion` | Hybrid deterministic classification of raw documents/pages to decide whether native text extraction suffices or OCR is required. |
| **Content Hash** | Shared Kernel | Deterministic cryptographic digest (SHA-256) of canonicalized input + prompt version + model parameters used for content-addressed caching and reproducibility. |
| **Taxonomy Slice** | `taxonomy` | Balanced, self-contained partition of a domain taxonomy sized for deterministic processing and bounded LLM context windows. |
| **Epistemic Gap** | `synthesis` | Missing, under-specified, or contradictory knowledge unit detected against taxonomy coverage rules prior to or during synthesis. |
| **Derivation & Coverage Validation** | `taxonomy` | Deterministic check verifying that synthesized artifacts trace back to source evidence and cover all required taxonomy nodes. |
| **Prompt Catalog** | `synthesis` | External, versioned SSOT of prompt templates decoupled from engine code and tracked in observability traces. |
| **Editorial / TTS Hygiene Audit** | `editorial` | Algorithmic inspection of generated narratives and narration scripts for structural, linguistic, and Text-to-Speech (TTS) readability invariants. |
| **PES Oracle** | Quality / Testing | Reference requirements, edge cases, and golden fixtures distilled from the legacy PES playground to verify SCX behavior without copy-pasting legacy code. |
