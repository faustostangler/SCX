# ADR-0002: Toolchain Quality Gate & Automated Architectural Fitness Functions

- **Status:** Proposed
- **Date:** 2026-12-23
- **Bounded Context:** Cross-cutting (Engineering Governance)

## 1. Context

In a build-to-learn Hexagonal codebase, architectural rules (layer direction, domain purity, import hygiene) decay quickly if enforced solely through manual code review. Furthermore, the Doctor Stangler Method requires deterministic verification of formatting, static typing, unit/contract tests, and mutation resistance (0 surviving mutants in `domain` and `application`).

## 2. Decision

We will enforce an automated **Quality Gate** and **Architectural Fitness Functions** from Step 0 via `uv` and `pyproject.toml`:

1. **Package & Environment Management:** `uv` with Python 3.12+ and deterministic `uv.lock`.
2. **Linting & Formatting:** `ruff` (`target-version = "py312"`, strict rule set `E, F, I, N, UP, B, SIM, RUF, PT`).
3. **Static Typing:** `mypy --strict` across `src/`.
4. **Unit, Contract & Architecture Testing:** `pytest` + `pytest-asyncio` + `pytest-cov`.
5. **Mutation Testing:** `mutmut` targeting `src/scx/domain` and `src/scx/application` with **0 surviving mutants** required per completed slice.
6. **Architectural Fitness Functions:**
   - `import-linter` contracts enforcing layer direction (`presentation`/`infrastructure` -> `application` -> `domain`) and forbidding outer-layer or config imports in `domain` and `application`.
   - AST-based pytest suite (`tests/architecture/test_hexagonal_boundaries.py`) verifying zero `src.` import prefixes and zero I/O framework imports inside `scx.domain`.

## 3. Alternatives Considered

1. **Manual Code Review Only for Layer Boundaries:**
   - *Pros:* Zero setup.
   - *Cons:* Boundary leaks slip in silently under time pressure.
   - *Rejected:* Architectural invariants must be executable tests.
2. **Poetry / pip-tools instead of `uv`:**
   - *Pros:* Mature ecosystems.
   - *Cons:* Slower resolution and heavier toolchain compared to single-binary `uv`.
   - *Rejected:* `uv` is standard across the workspace stack.

## 4. Consequences

- **Positive:** Every commit is objectively verified against architectural, typing, style, and mutation invariants from day one.
- **Negative:** Slightly higher upfront setup cost; strict typing and mutation gates require disciplined test design.
- **Neutral:** `sandbox/` is explicitly excluded from Ruff, Mypy, and Pytest so throwaway Architectural Spikes remain frictionless.
