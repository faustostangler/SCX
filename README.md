# Summa Chrestorum X (SCX)

Domain-agnostic engine for producing deep technical treatises (*Summas*, e.g. SCRef, SCEst, SCOnt) from heterogeneous raw corpora.

Built as a **build-to-learn** exemplar of Hexagonal Architecture, Domain-Driven Design (DDD), and the Doctor Stangler Method (ADR-first, TDD Red-Green-Refactor, 0 surviving mutants in core domain/application).

## Architecture Overview

- **Inside-Out (Domain-First):** Pure deterministic core (`src/scx/domain`) with zero framework or I/O dependencies.
- **Ports & Adapters:** Application layer (`src/scx/application`) defines use cases and abstract ports; Infrastructure (`src/scx/infrastructure`) implements concrete adapters behind Anti-Corruption Layers (ACLs).
- **Humble Presentation:** Thin entrypoints (`src/scx/presentation`) delegating all work to application use cases.
- **ADR Textbook:** Every architectural decision is documented in [`docs/adr/`](docs/adr/README.md) and domain vocabulary in [`docs/GLOSSARY.md`](docs/GLOSSARY.md).

## Quality Gate

```bash
uv sync
uv run ruff check .
uv run mypy src
uv run lint-imports
uv run pytest
```
