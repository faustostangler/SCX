# ADR-0002: Toolchain Quality Gate & Automated Architectural Fitness Functions

**Status:** Accepted
**Date:** 2026-12-23
**Decision Makers:** Lead Architect (Fausto Stangler), Principal Architect Agent
**Bounded Context & Subdomain Tier:** Cross-Cutting Engineering Governance — Supporting (Wardley: Commodity/Product tooling)
**KISS Hexagonal Gate:** Supporting Governance Infrastructure (enforces Full Hexagonal invariants on Core Subdomains)

## Context

In a build-to-learn Hexagonal codebase, architectural rules (inward layer dependencies, domain purity, import hygiene) erode rapidly if enforced only via manual review. Additionally, the Doctor Stangler Method requires objective, automated gates across Executable SDD, Classical TDD, property-based testing, mutation resistance, static typing, formatting, and supply-chain security.

## Decision

> "We will enforce a deterministic, automated Quality Gate and Architectural Fitness Functions from Step 0 via `uv` and `pyproject.toml` because executable architectural invariants prevent drift and turn every commit into a verified learning checkpoint."

### Abstract Toolchain Mapping (`stangler-doctor` §1.3)

| Pillar | Token | Primary Tool in SCX | Gate Threshold |
| :--- | :--- | :--- | :--- |
| Environment & Lockfile | `[ENV_EXEC]` | `uv` (Python 3.12+, `uv.lock`) | Deterministic sync |
| Unit, Property & Contract Tests | `[TEST_EXEC]` | `pytest` + `pytest-asyncio` + `pytest-cov` + `hypothesis` + `polyfactory` | 100% pass, 0 illicit skips |
| Boundary Fitness Functions | `[ARCH_EXEC]` | `import-linter` + AST suite (`tests/architecture/test_hexagonal_boundaries.py`) | 0 boundary / `src.` violations |
| Mutation Testing | `[MUTATION_EXEC]` | `mutmut` (via `stangler-pathologist` isolated branch) | **0 survivors** in `domain` & `application` (< 5% `infrastructure`) |
| Linting & Formatting | `[LINT_EXEC]` | `ruff check` + `ruff format --check` (`E, F, I, N, UP, B, SIM, RUF, PT`) | 0 errors |
| Static Type Checking | `[TYPE_EXEC]` | `mypy --strict` *(upgradeable to `ty` when ready)* | 0 errors, 0 unjustified `# type: ignore` |
| Supply-Chain Security | `[SEC_EXEC]` | `trivy` + SBOM (`CycloneDX`/`SPDX`) + `OpenVEX` *(enforced on dep/Docker changes in Step 3–4)* | 0 unmitigated High/Critical CVEs |
| Pre-Commit Tomography | — | `stangler-scheimpflug` Mode A | `APPROVED FOR COMMIT` |

### 3-Stage Fitness Function Maturation

1. **Step 0 (Active now):** Layer direction contract (`presentation`/`infrastructure` → `application` → `domain`), Domain purity forbidden-import contract, Application independence contract, and AST checks blocking `src.` prefixes and I/O framework imports in `scx.domain`.
2. **Step 1–2 (Per Vertical Slice):** Executable SDD (`docs/specs/SPEC-NNN-*.md` with Vacuity Check), Verification Harness audit (0 `pytest.mark.skip`, `docs/specs/tcb_debt.md` tracked), `Hypothesis` properties, Shared Port Contract suites, and `mutmut` 0-survivor gate.
3. **Step 3–4 (Multi-Context & Packaging):** Expand `import-linter` with *Independence* / *Acyclic siblings* contracts across the 5 Bounded Contexts, Langfuse `[EVAL_EXEC]` blocking gate, and `trivy` + SBOM + OpenVEX CI gate.

## Consequences

### Positive
- Architectural violations, type leaks, and weak tests fail fast locally before commit.
- `sandbox/` is excluded from Ruff, Mypy, and Pytest so Architectural Spikes remain frictionless and hermetic.
- Verification Harness prevents silent weakening of tests or type checks.

### Negative
- Slightly higher initial configuration surface and stricter discipline required for every PR/slice.

### Neutral
- `mypy --strict` is pinned now for universal CI compatibility; Astral `ty` can be added as a fast complementary `[TYPE_EXEC]` check without breaking existing contracts.

## Alternatives Considered

### Alternative A: Manual Code Review Only for Layer Boundaries
- **Pros:** Zero tooling setup.
- **Cons:** Accidental cross-layer imports slip through silently under iteration pressure.
- **Why rejected:** Architectural boundaries must be executable fitness functions.

### Alternative B: Poetry + Flake8 + Black + isort
- **Pros:** Mature legacy Python ecosystem.
- **Cons:** Slower dependency resolution, fragmented config files, redundant linters.
- **Why rejected:** `uv` + `ruff` provides single-binary speed and unified `pyproject.toml` SSOT per Doctor Stangler stack.

## Domain Model & Data Classification

- **Aggregates & Invariants:** Not applicable (engineering governance ADR; no runtime domain aggregates).
- **System of Record vs. Derived Data (DDIA):** `pyproject.toml` and `uv.lock` are the authoritative System of Record for dependencies and tool rules; `.venv/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, and `mutants/` are ephemeral Derived Data excluded via `.gitignore`.

## Cross-Context State Strategy

- **Boundary Violations Check:** Enforces zero illegal imports across layers today and across Bounded Contexts as context packages are created in Step 1+.
- **Event Segregation / Consistency / Saga:** Not applicable (build-time governance only).

## Resilience, SRE & Capacity

- **Resilience Quad:** Not applicable (local/CI developer toolchain).
- **SLO Bucket & Error Budget:** `NO_SLO` (developer workflow gate; target fast local feedback < 10s for unit + arch + lint + type checks).

## Security, Privacy & Threat Modeling (TMaC)

- **Trust Boundaries (`STRIDE` + `LINDDUN`):** Third-party PyPI dependency supply chain (mitigated via deterministic `uv.lock` and Step 3–4 `trivy` + SBOM + OpenVEX scanning) and secret leakage (mitigated via `.gitignore` excluding `.env*` while keeping `.env.example` tracked).
- **Zero Trust & Crypto Agility:** `N/A` at toolchain level.

## Regime A Formal Verification

- **Model Scope:** `N/A (not Regime A)`.

## Langfuse & Agentic Security Strategy

- **Scope for ADR-0002:** `N/A` (no LLM calls). `[EVAL_EXEC]` Langfuse blocking gate is reserved for Step 3–4 LLM ADRs.

## Compliance Gate

- [x] Hexagonal layers & `[ARCH_EXEC]` (`import-linter` + AST tests) configured and verified
- [x] `[TEST_EXEC]` includes `pytest`, `pytest-asyncio`, `pytest-cov`, `hypothesis`, `polyfactory`
- [x] `[MUTATION_EXEC]` (`mutmut`) scoped to `src/scx/domain` and `src/scx/application`
- [x] `[LINT_EXEC]` (`ruff`) and `[TYPE_EXEC]` (`mypy --strict`) configured with zero errors
- [x] `docs/specs/tcb_debt.md` initialized for Verification Harness tracking

## References

- Related ADRs: [ADR-0001](ADR-0001-hexagonal-architecture-and-bounded-contexts.md)
- Tooling Configuration: [pyproject.toml](../../pyproject.toml)
- Fitness Tests: [test_hexagonal_boundaries.py](../../tests/architecture/test_hexagonal_boundaries.py)
- TCB Debt Ledger: [docs/specs/tcb_debt.md](../specs/tcb_debt.md)
- KBB Reference: `kbb/technology_stack_reference.md`
