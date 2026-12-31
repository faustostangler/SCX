# SPEC-0002: Hub-and-Spoke Modular Monolith Boundaries and Shared Kernel Primitives

**Linked ADR:** [ADR-0002](../adr/ADR-0002-hub-and-spoke-modular-monolith.md)
**Status:** APPROVED
**Date:** 2026-12-30
**Bounded Context:** `cross-cutting` (`shared_kernel`, `contracts.epistemic`, Modular Monolith boundary fitness)

## 1. Overview & Objectives

Translate Accepted [ADR-0002](../adr/ADR-0002-hub-and-spoke-modular-monolith.md) (Layer 1 consequences, Layer 2 `Cross-Context State Strategy`, and `Compliance Gate`) into frozen executable acceptance criteria for **Wave 0**:

1. **Scoped Published Language Isolation (`scx.contracts.epistemic`):** Scaffold `src/scx/contracts/epistemic/` and enforce fail closed access strictly to `ingestion`, `synthesis`, `ontology`, and `reasoning` via `import-linter` (`ProtectedContract`) and AST architectural fitness tests, keeping both `shared_kernel` and `contracts.epistemic` pure with strict acyclic dependency direction (`shared_kernel <- contracts.epistemic <- allowed contexts`).
2. **Quality Harness Modernization (`[tool.mutmut]`):** Migrate `pyproject.toml` to warning free `mutmut 3.10+` keys (`source_paths`, `pytest_add_cli_args_test_selection`), include `src/scx/contracts/epistemic` in mutation scope, and scaffold `tests/contracts/__init__.py`.
3. **Minimal Pure `shared_kernel` Value Objects & Error Algebra:** Deliver eight zero I/O, frozen, construction validated Python 3.12 primitives in `src/scx/shared_kernel/` (`Result[T, E]` via `Ok[T]` / `Err[E]`, `ContentHash`, `DomainProfileId`, `LeafDigests`, `SourceTier`, `ProvenanceTag`, `EventEnvelope[T]`, `QuarantineRecord`) verified to `0` surviving mutants.

## 2. Domain Invariants, Error Algebra & Vacuity Check

Wave 0 contains pure Value Objects and architectural boundary rules with zero mutable Aggregate Roots and zero persistence I/O.

### 2.1 Value Object Construction Invariants

| Symbol | Module | Representation | Mandatory Invariants at Construction |
| :--- | :--- | :--- | :--- |
| `Ok[T]`, `Err[E]`, `Result[T, E]` | `scx.shared_kernel.result` | Frozen generic dataclasses (`slots=True`), PEP 695 `type Result[T, E] = Ok[T] \| Err[E]` | Immutable value/error carrier; `Ok.unwrap()` returns `T`, `Ok.unwrap_err()` raises `ValueError` (`Never`); `Err.unwrap()` raises `ValueError` (`Never`), `Err.unwrap_err()` returns `E`; pure `is_ok`, `is_err`, `map`, `map_err` preserve union type narrowing under `mypy --strict`. |
| `ContentHash` | `scx.shared_kernel.hashing` | Frozen dataclass (`slots=True`), `value: str` | `re.compile(r"[0-9a-f]{64}", re.ASCII).fullmatch(value)` MUST match (rejects uppercase, non hex, length `!= 64`, trailing `\n`). `from_text(text)` applies `unicodedata.normalize("NFKC", text).encode("utf-8")` then `SHA-256`. `from_bytes(data)` applies `SHA-256`. `from_parts(*parts)` requires `len(parts) >= 1` and hashes length prefixed `UTF-8 NFKC` frames (`<byte_len>:<utf8_nfkc_bytes>;`) ensuring injectivity. |
| `LeafDigests` | `scx.shared_kernel.hashing` | Frozen dataclass (`slots=True`) with 4 `ContentHash` fields | `prose_hash`, `claims_hash`, `rdf_hash`, `leaf_hash` MUST be `ContentHash` instances. `from_components(..., ontology_version, rules_version)` validates both version strings as non blank trimmed strings and computes `leaf_hash` deterministically via `ContentHash.from_parts(prose_hash.value, claims_hash.value, rdf_hash.value, ontology_version, rules_version)`. |
| `DomainProfileId` | `scx.shared_kernel.identifiers` | Frozen dataclass (`slots=True`), `value: str` | `re.compile(r"[a-z][a-z0-9_-]{1,63}", re.ASCII).fullmatch(value)` MUST match (2 to 64 lowercase ASCII chars, starts with `[a-z]`, safe for `data/<x_id>/`; rejects uppercase, spaces, `.`, `..`, `/`, `\`, control chars, trailing `\n`). |
| `SourceTier` | `scx.shared_kernel.provenance` | `IntEnum` | Closed members: `AUTHORITATIVE = 1`, `TECHNICAL = 2`, `EXPLANATORY = 3`. `outranks(other)` returns `int(self) < int(other)` encoding epistemic dominance `1 > 2 > 3`. |
| `ProvenanceTag` | `scx.shared_kernel.provenance` | `StrEnum` | Closed members: `CORPUS = "CORPUS"`, `EXTERNAL_FETCH = "EXTERNAL_FETCH"`, `STRUCTURED_RECORD = "STRUCTURED_RECORD"`, `OPEN = "OPEN"`. |
| `EventEnvelope[T]` | `scx.shared_kernel.events` | Frozen generic dataclass (`slots=True`) | Fields: `event_id`, `event_type`, `schema_version`, `occurred_at`, `trace_id`, `idempotency_key`, `payload: T`. `event_id`, `event_type`, `trace_id`, `idempotency_key` MUST be non blank trimmed strings (`bool(s) and s == s.strip()`). `schema_version` MUST match `re.compile(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", re.ASCII).fullmatch(...)`. `occurred_at` MUST be timezone aware (`tzinfo is not None and utcoffset() is not None`). |
| `QuarantineRecord` | `scx.shared_kernel.quarantine` | Frozen dataclass (`slots=True`) | Fields: `gate_name`, `artifact_id`, `reason_code`, `details`, `recorded_at`. All four string fields MUST be non blank trimmed strings. `recorded_at` MUST be timezone aware. |

### 2.2 Error Algebra

* **Construction Violations (Programmer / Boundary Validation Errors):** Invalid primitive arguments raise `ValueError` immediately inside `__post_init__` or factory methods, making invalid Value Object states unrepresentable.
* **Domain & Application Operations:** `Result[T, E]` (`Ok[T] | Err[E]`) provides the universal zero dependency typed Error Algebra consumed by all ten Bounded Contexts in Waves 1..5.

### 2.3 Vacuity Check (Mandatory)

| Check | Verification Evidence | Status |
| :--- | :--- | :---: |
| Satisfiable preconditions | Every VO has concrete valid witnesses (`"a" * 64`, `"ophthalmology_refraction"`, `datetime(2026, 12, 30, tzinfo=UTC)`, `SourceTier.AUTHORITATIVE`, `ProvenanceTag.CORPUS`) and concrete invalid witnesses (`"A" * 64`, `"../etc"`, naive `datetime(2026, 12, 30)`). | [x] |
| Non tautological postconditions | Removing regex `fullmatch`, dropping `NFKC`, inverting `outranks`, omitting length prefix framing in `from_parts`, or skipping `utcoffset()` causes explicit unit and `Hypothesis` test failures and `mutmut` kills. | [x] |
| Zero contradictory or dead rules | All `import-linter` contracts (`15` total) are mutually satisfiable (`shared_kernel` has zero internal imports; `contracts.epistemic` imports at most `shared_kernel`). All validation branches in `__post_init__` are reachable without triggering `mypy --strict` `warn_unreachable`. | [x] |

## 3. Classical TDD & Verification Strategy Classification

* **Architectural Fitness Functions (`[ARCH_EXEC]`):** `uv run lint-imports` (`15` contracts: `10` Hexagonal layer contracts, `1` sibling independence contract, `1` `shared_kernel` purity contract forbidding `scx.contracts`, `1` domain purity contract, `1` `protected` contract on `scx.contracts.epistemic`, `1` purity contract on `scx.contracts.epistemic`) paired with AST checks in `tests/architecture/test_hexagonal_boundaries.py`.
* **Output Based Unit Tests (Functional Core, Preferred #1):** Pure functions and factory outputs (`ContentHash.from_text`, `from_bytes`, `from_parts`, `LeafDigests.from_components`, `SourceTier.outranks`, `Ok`/`Err` combinators); zero mocks.
* **State Based Unit Tests (Preferred #2):** Construction acceptance, immutability (`FrozenInstanceError`), equality/hashing, string conversion, and `ValueError` rejection across all eight VOs.
* **Property Based Tests (`Hypothesis`):** Algebraic laws, Unicode `NFKC` idempotency, injective composite framing, strict total ordering, and adversarial slug/hex/datetime fuzzing.
* **Shared Port Contract Suite:** Wave 0 defines zero I/O Ports; `tests/contracts/__init__.py` is created so Wave 1 (`OntologyPackPort`) attaches Shared Port Contract suites immediately.
* **Communication Based Tests / CDC / E2E / LLM Evals:** Inapplicable in Wave 0 (zero external I/O, zero HTTP/CLI endpoints, zero LLM calls).

## 4. Executable Acceptance Criteria (ATDD / Given-When-Then)

### Scenario 1: Scoped `epistemic_contracts` Isolation & Purity (`ADR-0002` Cross Context Strategy)
* **Given:** Packages `src/scx/contracts/__init__.py` and `src/scx/contracts/epistemic/__init__.py` exist alongside the ten Bounded Contexts, two thin exporters, and `shared_kernel`.
* **When:** `uv run lint-imports` and `uv run pytest tests/architecture` execute.
* **Then:** All `15` `import-linter` contracts report `KEPT`, `scx.contracts.epistemic` is protected so only `scx.ingestion`, `scx.synthesis`, `scx.ontology`, and `scx.reasoning` may import it, `scx.shared_kernel` forbids `scx.contracts`, and AST purity checks verify zero forbidden framework imports inside `shared_kernel`, `contracts/epistemic`, and every context `domain/` layer.

### Scenario 2: Warning Free `mutmut 3.10+` Configuration
* **Given:** `[tool.mutmut]` in `pyproject.toml` declares `source_paths` (including `src/scx/shared_kernel` and `src/scx/contracts/epistemic`) and `pytest_add_cli_args_test_selection = ["tests/unit", "tests/contracts"]`, and `tests/contracts/__init__.py` exists on disk.
* **When:** `uv run mutmut --version` and `uv run mutmut run 'scx.shared_kernel.*'` execute.
* **Then:** `mutmut` emits zero deprecation warnings and achieves `0` surviving mutants across `src/scx/shared_kernel/`.

### Scenario 3: `Result[T, E]` Error Algebra & Type Narrowing
* **Given:** `Ok(42)` and `Err("invalid_profile")` instances typed under `Result[int, str]`.
* **When:** Callers pattern match via `match/case` or invoke `is_ok()`, `is_err()`, `unwrap()`, `unwrap_err()`, `map()`, `map_err()`.
* **Then:** `Ok(42)` reports `is_ok() is True`, `is_err() is False`, `unwrap() == 42`, `map(lambda x: x + 1) == Ok(43)`, `map_err(str.upper) == Ok(42)`, and raises `ValueError` on `unwrap_err()`; `Err("invalid_profile")` reports `is_ok() is False`, `is_err() is True`, `unwrap_err() == "invalid_profile"`, `map(lambda x: x + 1) == Err("invalid_profile")`, `map_err(str.upper) == Err("INVALID_PROFILE")`, and raises `ValueError` on `unwrap()`. Both instances are frozen and hashable when payloads are hashable.

### Scenario 4: `ContentHash` Deterministic `UTF-8 NFKC` Hashing & Strict Validation
* **Given:** Equivalent Unicode inputs (`"ﬁle café"` with ligature `\ufb01` and decomposed `e\u0301` vs `"file café"` in NFC), binary bytes, or ordered string parts `("ab", "c")` vs `("a", "bc")`.
* **When:** `ContentHash.from_text(...)`, `ContentHash.from_bytes(...)`, `ContentHash.from_parts(...)`, or direct `ContentHash(raw)` is invoked.
* **Then:** Equivalent `NFKC` strings yield identical `ContentHash` values; `from_parts("ab", "c") != from_parts("a", "bc")`; `from_parts()` with zero arguments raises `ValueError`; direct `ContentHash(raw)` accepts strictly 64 lowercase ASCII hex digits and rejects uppercase hex, shorter/longer strings, non hex characters, and trailing newlines (`"a" * 64 + "\n"`).

### Scenario 5: `LeafDigests` Layer Segregated Recompilation Digests
* **Given:** Valid `ContentHash` values for `prose_hash`, `claims_hash`, `rdf_hash`, plus trimmed non blank `ontology_version` and `rules_version`.
* **When:** `LeafDigests.from_components(...)` constructs an instance, and a second instance changes only `prose_hash` (or only `ontology_version`).
* **Then:** Both instances are frozen; changing `prose_hash` leaves `claims_hash` and `rdf_hash` unchanged while changing `leaf_hash`; changing `ontology_version` or `rules_version` changes `leaf_hash`; blank or whitespace padded `ontology_version` / `rules_version` raises `ValueError`.

### Scenario 6: `DomainProfileId` Filesystem Safe Namespace Isolation
* **Given:** Candidate domain identifier strings.
* **When:** `DomainProfileId(value)` is constructed.
* **Then:** Valid slugs (`"ab"`, `"ophthalmology_refraction"`, `"dre-br-2026"`, `"a" + "0" * 63`) succeed and `str(profile_id) == value`; invalid candidates (`""`, `"a"`, `"a" * 65`, `"1abc"`, `"Ophthalmology"`, `"../escape"`, `"a/b"`, `"a\\b"`, `"a b"`, `"ophth\n"`) raise `ValueError`.

### Scenario 7: `SourceTier` Dominance & `ProvenanceTag` Closed Vocabulary
* **Given:** All members of `SourceTier` (`AUTHORITATIVE=1`, `TECHNICAL=2`, `EXPLANATORY=3`) and `ProvenanceTag` (`CORPUS`, `EXTERNAL_FETCH`, `STRUCTURED_RECORD`, `OPEN`).
* **When:** Authority dominance is evaluated via `outranks()` and tags are inspected/serialized.
* **Then:** `AUTHORITATIVE.outranks(TECHNICAL)` is `True`, `TECHNICAL.outranks(EXPLANATORY)` is `True`, `AUTHORITATIVE.outranks(EXPLANATORY)` is `True`, equal tiers return `False`, and lower authority tiers never outrank higher ones. `ProvenanceTag` contains exactly the four closed uppercase string members.

### Scenario 8: `EventEnvelope[T]` & `QuarantineRecord` Boundary Validation
* **Given:** Valid metadata strings, valid SemVer `schema_version` (`"1.0"` or `"1.2.3"`), timezone aware `datetime` (`UTC` or fixed `timezone(timedelta(hours=-3))`), and typed payload.
* **When:** `EventEnvelope(...)` or `QuarantineRecord(...)` is constructed.
* **Then:** Valid inputs construct immutable envelopes preserving `payload` verbatim; naive `datetime` (`tzinfo=None`), custom `tzinfo` returning `utcoffset() is None`, empty/whitespace only strings, strings with leading/trailing spaces, or malformed `schema_version` (`""`, `"v1.0"`, `"1"`, `"1.0.0.0"`, `"1.0\n"`) raise `ValueError`.

### Scenario 9: Explicit `shared_kernel` Public Surface (`__all__`)
* **Given:** `scx.shared_kernel` package.
* **When:** `scx.shared_kernel.__all__` is inspected and imported.
* **Then:** `__all__` exposes strictly `["ContentHash", "DomainProfileId", "Err", "EventEnvelope", "LeafDigests", "Ok", "ProvenanceTag", "QuarantineRecord", "Result", "SourceTier"]` and zero private validation helpers leak into `__all__`.

## 5. Property Invariants (`Hypothesis`) & Boundary Table

| Target / Property | Input Domain / Boundary | Expected Invariant or Error |
| :--- | :--- | :--- |
| `ContentHash(raw)` | `len != 64`, uppercase `[A-F]`, non hex, `"a"*64 + "\n"` | Raises `ValueError` |
| `ContentHash.from_text` | Arbitrary Unicode `st.text()` | Idempotent: `from_text(t) == from_text(unicodedata.normalize("NFKC", t))`; `len(h.value) == 64` |
| `ContentHash.from_bytes` | Arbitrary `st.binary()` | Deterministic: `from_bytes(b) == from_bytes(b)`; matches `hashlib.sha256(b).hexdigest()` |
| `ContentHash.from_parts` | Distinct `tuple[str, ...]` of length `>= 1` after NFKC | Injective framing: `nfkc(p1) != nfkc(p2) => from_parts(*p1) != from_parts(*p2)`; empty `*parts` raises `ValueError` |
| `LeafDigests.from_components` | Any `ContentHash` triple + valid versions; blank/padded versions | Deterministic `leaf_hash`; mutating any single input changes `leaf_hash`; blank/padded version raises `ValueError` |
| `DomainProfileId(raw)` | `len < 2`, `len > 64`, leading digit/`_`/`-`, uppercase, `.`, `/`, `\`, whitespace, `\n` | Valid regex `[a-z][a-z0-9_-]{1,63}` accepted; all outside strings raise `ValueError` |
| `Result[T, E]` | Arbitrary `T`, `E` via `st.integers()` / `st.text()` | Functor identity `Ok(x).map(lambda v: v) == Ok(x)`; `Err(e).map(f) == Err(e)`; `Ok(x).map_err(g) == Ok(x)`; `is_ok() != is_err()` |
| `SourceTier.outranks` | All `(a, b, c)` triples in `SourceTier` | Irreflexive (`not a.outranks(a)`), asymmetric (`a.outranks(b) => not b.outranks(a)`), transitive (`a > b and b > c => a > c`) |
| `EventEnvelope[T]` | Naive `datetime` (`tzinfo=None`), null `utcoffset()`, invalid `schema_version`, blank/padded string fields | Raises `ValueError`; aware datetimes + valid fields preserve `payload` identically |
| `QuarantineRecord` | Naive `datetime`, null `utcoffset()`, blank/padded `gate_name`/`artifact_id`/`reason_code`/`details` | Raises `ValueError`; aware datetimes + trimmed non blank fields succeed and are frozen |

## 6. Resilience & Failure Mode Scenarios

Wave 0 introduces zero outbound I/O adapters or network clients. `EventEnvelope.idempotency_key` and `QuarantineRecord` establish the pure data contracts consumed by downstream Resilience Quad adapters in `ADR-0007` and `ADR-0008`.

## 7. Regression Anchors

Not applicable (greenfield Wave 0 specification; zero prior defect).

## 8. Observability, Security & TCB Debt Ledger

* **Observability:** Zero runtime logging or telemetry emitters inside `shared_kernel` (pure zero I/O Functional Core); `EventEnvelope.trace_id` carries distributed trace correlation without coupling to OpenTelemetry or Langfuse SDKs.
* **Security:** `DomainProfileId` strictly enforces `[a-z][a-z0-9_-]{1,63}` with `re.ASCII` and `fullmatch`, eliminating filesystem path traversal (`../`, `/`, `\`) when constructing isolated per domain paths `data/<x_id>/`.
* **TCB Debt Ledger (`docs/specs/tcb_debt.md`):** `None` added in Wave 0. All Wave 0 architectural and domain invariants are mechanically enforced via `import-linter`, AST fitness checks, `mypy --strict`, construction time validation, `Hypothesis` property tests, and `mutmut` (`0` survivors).
