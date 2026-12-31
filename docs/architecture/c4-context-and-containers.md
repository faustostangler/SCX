# SCX Architecture Diagrams (C4 Level 1 & Level 2)

Living architecture views for **Summa Chrestorum X (`SCX`)**, aligned with [`ADR-0002`](../adr/ADR-0002-hub-and-spoke-modular-monolith.md) and [`CONTEXT-MAP.md`](../../CONTEXT-MAP.md).

---

## C4 Level 1: System Context

Shows `SCX` as a local-first Neuro-Symbolic Knowledge Compiler interacting with the Lead Architect / Clinician, external sources, LLM providers (fail-closed local when `contains_phi=True`), and downstream knowledge outputs.

```mermaid
flowchart TB
    USER["Lead Architect / Clinician / Researcher"]

    subgraph EXTERNAL["External Sources and Providers"]
        PUBMED["PubMed / OpenAlex / Web / YouTube"]
        LOCAL_RAW["Local Corpora (PDF, Clinical Records, DRE/XBRL, Legal Norms)"]
        CLOUD_LLM["Cloud LLM API (Gemini via google-genai)"]
        LOCAL_LLM["Local LLM Runtime (Ollama / vLLM — Mandatory under PHI)"]
        LANGFUSE["Langfuse Telemetry (Redacted Traces & Evals)"]
    end

    SCX["Summa Chrestorum X (SCX) — Local-First Modular Monolith Compiler"]

    subgraph OUTPUTS["Compiled Knowledge Artifacts"]
        KG["Formal Knowledge Graph (Oxigraph RDF 1.2 + OWL 2 RL + SSSOM)"]
        ANALYTICS["Quantitative & Reasoning Views (DuckDB + rustworkx + Z3/CP-SAT)"]
        OBSIDIAN["Obsidian Atomic Notes (PES Vault)"]
        COMPENDIUM["Living Compendium (Markdown / HTML / PDF / LaTeX / EPUB)"]
        VIDEO["Educational Videos (MP4 / NotebookLM Export)"]
    end

    USER -->|"CLI Typer (M1) / Web UI (M2)"| SCX
    PUBMED -->|"Discovery & Screening"| SCX
    LOCAL_RAW -->|"Direct Local Ingestion"| SCX
    SCX -->|"Non-PHI Runs Only"| CLOUD_LLM
    SCX -->|"PHI Runs (Fail-Closed LGPD)"| LOCAL_LLM
    SCX -->|"Redacted Spans"| LANGFUSE

    SCX --> KG
    SCX --> ANALYTICS
    SCX --> OBSIDIAN
    SCX --> COMPENDIUM
    SCX --> VIDEO
```

---

## C4 Level 2: Containers & Modular Monolith Topology

Shows the Three-Layer Hub-and-Spoke Modular Monolith (`10` Bounded Contexts, `2` Thin Exporters, minimal `shared_kernel`, scoped `epistemic_contracts`), authoritative `System of Record` directories, and per-domain rebuildable `Derived Data` stores under `data/<x_id>/`.

```mermaid
flowchart TB
    subgraph SOR["System of Record (Git / Authoritative FS)"]
        PROFILES["profiles/ (DomainProfile YAML)"]
        PACKS["packs/ (Reusable OntologyPacks)"]
        PROMPTS["prompts/ (Versioned Prompts)"]
        RAW["raw/ (Source Documents)"]
        VAULT["compliance vault (LGPD Forgettable Payloads)"]
    end

    subgraph L0["Layer 0: Evidence, Compliance and Canonization"]
        DP["domain_profile (Core — Read-Only Provider)"]
        COMP["compliance (Supporting / ACL — LGPD & PHI Guard)"]
        DISC["discovery (Supporting — Optional External Search)"]
        ING["ingestion (Supporting / ACL — Docling, JATS, XBRL, Negation/Laterality)"]
        TAX["taxonomy (Core — RAPTOR, KET-RAG, Splink Step 1, MECE-DAG, Conflict Ledger)"]
    end

    subgraph L1["Layer 1: Immutable Epistemic Hub & Scoped Contracts"]
        SYN["synthesis (Core — STORM + CRAG, Gate 1 -> CanonicalLeaf + LeafDigests)"]
        EP_CONTRACTS["epistemic_contracts (Scoped Published Language: EpistemicUnit, SCX Core)"]
        KERNEL["shared_kernel (Minimal Primitives: ContentHash, SourceTier, EventEnvelope)"]
    end

    subgraph L2["Layer 2: Independent One-Way Spokes & Thin Exporters"]
        ONT["ontology (Core — SHACL CWA Gate, OWL 2 RL, SSSOM Step 2, Quarantine)"]
        REA["reasoning (Core — SPARQL, rustworkx, AMIE 3/FCA, DuckDB, Z3/CP-SAT)"]
        PED["pedagogy (Core — Storyboard IR, Gate 2 & Gate 3)"]
        PROD["production (Supporting — Outbound Media Adapters: TTS, Manim, Remotion)"]
        PES["pes_export (Thin Exporter — Obsidian Notes)"]
        COMP_EXP["compendium_export (Thin Exporter — Topological Compendium)"]
    end

    subgraph DERIVED["Derived Data per Domain X (data/<x_id>/ — Rebuildable)"]
        SQLITE["SQLite WAL + FTS5 + sqlite-vec (Chunks, Checkpoints, Transitive Catalogs, Quarantine)"]
        OXI["Embedded pyoxigraph (Named Graphs: staging, curated, case_records, inferred, tombstones)"]
        DUCK["DuckDB / Parquet (Numerical Series, DRE Tables, Mirrors)"]
    end

    PROFILES --> DP
    PACKS --> DP
    RAW --> ING
    VAULT --> COMP

    DP --> ING
    DP --> TAX
    DP --> ONT
    COMP --> ING
    COMP --> SYN
    DISC --> ING
    ING --> TAX
    ING -->|"Direct Structured EpistemicUnit"| EP_CONTRACTS
    ING --> DUCK
    ING --> SQLITE

    TAX --> SYN
    TAX --> COMP_EXP
    SYN -->|"TBOX_AXIOM / ABOX_ASSERTION"| EP_CONTRACTS
    SYN --> PED
    SYN --> PES
    SYN --> COMP_EXP

    EP_CONTRACTS --> ONT
    ONT --> OXI
    ONT --> SQLITE
    ONT --> REA
    ONT --> PES
    DUCK --> REA
    PED --> PROD

    KERNEL -.-> L0
    KERNEL -.-> L1
    KERNEL -.-> L2
```
