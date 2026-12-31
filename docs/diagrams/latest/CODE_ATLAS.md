# SCX Latest 4-Zoom Code Atlas (`f25b0f5`)

Modules: `55` (`8` populated) | LOC: `752` | Classes: `10` | Methods: `23` | Functions: `2` | Tests: `49`

## Zoom 0 — Strategic Hub-and-Spoke View

```mermaid
flowchart TD
    classDef kernel fill:#fef3c7,stroke:#f59e0b,color:#451a03
    classDef contracts fill:#f3e8ff,stroke:#a855f7,color:#3b0764
    classDef runtime fill:#e0f2fe,stroke:#3b82f6,color:#0f172a
    classDef active fill:#dcfce7,stroke:#22c55e,color:#14532d
    classDef exporter fill:#ccfbf1,stroke:#14b8a6,color:#134e4a
    classDef stub fill:#f8fafc,stroke:#94a3b8,stroke-dasharray:4 3,color:#475569
    subgraph zone_Kernel___Contracts["Kernel & Contracts"]
        ctx_contracts["<b>contracts</b><br/><span style='font-size:11px;opacity:0.78'>2 files • 0c 0fn 0m • 10 LOC</span>"]:::stub
        ctx_shared_kernel["<b>shared_kernel</b><br/><span style='font-size:11px;opacity:0.78'>8 files • 9c 2fn 23m • 560 LOC</span>"]:::kernel
    end
    subgraph zone_Bounded_Contexts["Bounded Contexts"]
        ctx_compliance["<b>compliance</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_discovery["<b>discovery</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_domain_profile["<b>domain_profile</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_ingestion["<b>ingestion</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_ontology["<b>ontology</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_pedagogy["<b>pedagogy</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_production["<b>production</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_reasoning["<b>reasoning</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_synthesis["<b>synthesis</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
        ctx_taxonomy["<b>taxonomy</b><br/><span style='font-size:11px;opacity:0.78'>4 files • 0c 0fn 0m • 12 LOC</span>"]:::stub
    end
    subgraph zone_Thin_Exporters["Thin Exporters"]
        ctx_compendium_export["<b>compendium_export</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 0c 0fn 0m • 3 LOC</span>"]:::stub
        ctx_pes_export["<b>pes_export</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 0c 0fn 0m • 3 LOC</span>"]:::stub
    end
    subgraph zone_Runtime_Shell["Runtime Shell"]
        ctx_config["<b>config</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 1c 0fn 0m • 44 LOC</span>"]:::runtime
        ctx_presentation["<b>presentation</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 0c 0fn 0m • 3 LOC</span>"]:::stub
        ctx_scx["<b>scx</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 0c 0fn 0m • 9 LOC</span>"]:::stub
    end
```

## Zoom 1 — Module & Dependency Graph

```mermaid
flowchart TD
    classDef populated fill:#e0f2fe,stroke:#3b82f6,color:#0f172a
    classDef kernel fill:#fef3c7,stroke:#f59e0b,color:#451a03
    classDef stub fill:#f8fafc,stroke:#94a3b8,stroke-dasharray:4 3,color:#475569
    subgraph grp_config["config"]
        mod_scx_config["<b>config</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 44 LOC</span>"]:::populated
    end
    subgraph grp_shared_kernel["shared_kernel"]
        mod_scx_shared_kernel__validation["<b>shared_kernel._validation</b><br/><span style='font-size:11px;opacity:0.78'>0c / 2f / 0t • 37 LOC</span>"]:::kernel
        mod_scx_shared_kernel_events["<b>shared_kernel.events</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 68 LOC</span>"]:::kernel
        mod_scx_shared_kernel_hashing["<b>shared_kernel.hashing</b><br/><span style='font-size:11px;opacity:0.78'>2c / 0f / 0t • 169 LOC</span>"]:::kernel
        mod_scx_shared_kernel_identifiers["<b>shared_kernel.identifiers</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 41 LOC</span>"]:::kernel
        mod_scx_shared_kernel_provenance["<b>shared_kernel.provenance</b><br/><span style='font-size:11px;opacity:0.78'>2c / 0f / 0t • 59 LOC</span>"]:::kernel
        mod_scx_shared_kernel_quarantine["<b>shared_kernel.quarantine</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 53 LOC</span>"]:::kernel
        mod_scx_shared_kernel_result["<b>shared_kernel.result</b><br/><span style='font-size:11px;opacity:0.78'>2c / 0f / 1t • 112 LOC</span>"]:::kernel
    end
    mod_scx_shared_kernel_events --> mod_scx_shared_kernel__validation
    mod_scx_shared_kernel_hashing --> mod_scx_shared_kernel__validation
    mod_scx_shared_kernel_quarantine --> mod_scx_shared_kernel__validation
```

## Zoom 2 — Classes, Fields, Enums & Compositions

```mermaid
classDiagram
    class SCXSettings {
        <<settings>>
        +environment: Literal
        +log_level: Literal
        +profiles_dir: Path
        +packs_dir: Path
        +prompts_dir: Path
        +data_dir: Path
    }
    class mod_validation_fns {
        <<module>>
        +require_trimmed_non_empty(value: str, field_name: str) : None
        +require_aware_datetime(value: datetime, field_name: str) : None
    }
    class EventEnvelope {
        <<dataclass>>
        +event_id: str
        +event_type: str
        +schema_version: str
        +occurred_at: datetime
        +trace_id: str
        +idempotency_key: str
        +payload: T
        +__post_init__(self) : None
    }
    class ContentHash {
        <<dataclass>>
        +value: str
        +__post_init__(self) : None
        +from_text(cls, text: str) : ContentHash
        +from_bytes(cls, data: bytes) : ContentHash
        +from_parts(cls, *parts: str) : ContentHash
        +__str__(self) : str
    }
    class LeafDigests {
        <<dataclass>>
        +prose_hash: ContentHash
        +claims_hash: ContentHash
        +rdf_hash: ContentHash
        +leaf_hash: ContentHash
        +from_components(cls, *, prose_hash: ContentHash, claims_hash: ContentHash, rdf_hash: ContentH...
    }
    class DomainProfileId {
        <<dataclass>>
        +value: str
        +__post_init__(self) : None
        +__str__(self) : str
    }
    class SourceTier {
        <<enum>>
        +AUTHORITATIVE = 1
        +TECHNICAL = 2
        +EXPLANATORY = 3
        +outranks(self, other: SourceTier) : bool
    }
    class ProvenanceTag {
        <<enum>>
        +CORPUS = CORPUS
        +EXTERNAL_FETCH = EXTERNAL_FETCH
        +STRUCTURED_RECORD = STRUCTURED_RECORD
        +OPEN = OPEN
    }
    class QuarantineRecord {
        <<dataclass>>
        +gate_name: str
        +artifact_id: str
        +reason_code: str
        +details: str
        +recorded_at: datetime
        +__post_init__(self) : None
    }
    class Ok {
        <<dataclass>>
        +value: T
        +is_ok(self) : bool
        +is_err(self) : bool
        +unwrap(self) : T
        +unwrap_err(self) : Never
        +map~U~(self, fn: Callable) : Ok~U~
        +map_err~F~(self, fn: Callable) : Ok~T~
    }
    class Err {
        <<dataclass>>
        +error: E
        +is_ok(self) : bool
        +is_err(self) : bool
        +unwrap(self) : Never
        +unwrap_err(self) : E
        +map~U~(self, fn: Callable) : Err~E~
        +map_err~F~(self, fn: Callable) : Err~F~
    }
    class mod_result_fns {
        <<module>>
        +type Result = Ok or Err
    }
    LeafDigests *-- ContentHash : prose_hash
    LeafDigests *-- ContentHash : claims_hash
    LeafDigests *-- ContentHash : rdf_hash
    LeafDigests *-- ContentHash : leaf_hash
```

## Zoom 3 — Behavioral Call Graph & Raised Exceptions

```mermaid
flowchart LR
    classDef callable fill:#e0f2fe,stroke:#3b82f6,color:#0f172a
    classDef raises fill:#ffe4e6,stroke:#f43f5e,color:#881337
    classDef ext fill:#f8fafc,stroke:#94a3b8,color:#475569
    subgraph bg_scx_shared_kernel__validation["shared_kernel._validation"]
        fn_scx_shared_kernel__validation_require_trimmed_non_empty["<b>require_trimmed_non_empty()</b><br/><span style='font-size:11px;opacity:0.78'>CC=3 • Validate that a string is non-em...</span>"]:::callable
        fn_scx_shared_kernel__validation_require_aware_datetime["<b>require_aware_datetime()</b><br/><span style='font-size:11px;opacity:0.78'>CC=3 • Validate that a datetime carries...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_events["shared_kernel.events"]
        fn_scx_shared_kernel_events_EventEnvelope___post_init["<b>EventEnvelope.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=2 • Enforce all EventEnvelope metada...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_hashing["shared_kernel.hashing"]
        fn_scx_shared_kernel_hashing_ContentHash___post_init["<b>ContentHash.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=2 • Enforce the 64-character lowerca...</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash_from_text["<b>ContentHash.from_text()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Hash text after NFKC Unicode nor...</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash_from_bytes["<b>ContentHash.from_bytes()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Hash raw bytes using SHA-256.</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash_from_parts["<b>ContentHash.from_parts()</b><br/><span style='font-size:11px;opacity:0.78'>CC=3 • Hash one or more text parts usin...</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash___str["<b>ContentHash.__str__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the canonical lowercase h...</span>"]:::callable
        fn_scx_shared_kernel_hashing_LeafDigests_from_components["<b>LeafDigests.from_components()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Construct LeafDigests after vali...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_identifiers["shared_kernel.identifiers"]
        fn_scx_shared_kernel_identifiers_DomainProfileId___post_init["<b>DomainProfileId.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=2 • Enforce the strict ASCII slug in...</span>"]:::callable
        fn_scx_shared_kernel_identifiers_DomainProfileId___str["<b>DomainProfileId.__str__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the canonical identifier...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_provenance["shared_kernel.provenance"]
        fn_scx_shared_kernel_provenance_SourceTier_outranks["<b>SourceTier.outranks()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return whether this tier holds s...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_quarantine["shared_kernel.quarantine"]
        fn_scx_shared_kernel_quarantine_QuarantineRecord___post_init["<b>QuarantineRecord.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Enforce trimmed audit metadata a...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_result["shared_kernel.result"]
        fn_scx_shared_kernel_result_Ok_is_ok["<b>Ok.is_ok()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return True because this variant...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_is_err["<b>Ok.is_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return False because this varian...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_unwrap["<b>Ok.unwrap()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the wrapped success value.</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_unwrap_err["<b>Ok.unwrap_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Raise ValueError unconditionally...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_map["<b>Ok.map()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Apply fn to the wrapped value an...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_map_err["<b>Ok.map_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return self unchanged without in...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_is_ok["<b>Err.is_ok()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return False because this varian...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_is_err["<b>Err.is_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return True because this variant...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_unwrap["<b>Err.unwrap()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Raise ValueError unconditionally...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_unwrap_err["<b>Err.unwrap_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the wrapped error value.</span>"]:::callable
        fn_scx_shared_kernel_result_Err_map["<b>Err.map()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return self unchanged without in...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_map_err["<b>Err.map_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Apply fn to the wrapped error an...</span>"]:::callable
    end
    exc_ValueError(["raises ValueError"]):::raises
    fn_scx_shared_kernel__validation_require_trimmed_non_empty -->|raises| exc_ValueError
    fn_scx_shared_kernel__validation_require_aware_datetime -->|raises| exc_ValueError
    fn_scx_shared_kernel_events_EventEnvelope___post_init -->|calls| fn_scx_shared_kernel__validation_require_aware_datetime
    fn_scx_shared_kernel_events_EventEnvelope___post_init -->|calls| fn_scx_shared_kernel__validation_require_trimmed_non_empty
    fn_scx_shared_kernel_events_EventEnvelope___post_init -->|raises| exc_ValueError
    fn_scx_shared_kernel_hashing_ContentHash___post_init -->|raises| exc_ValueError
    fn_scx_shared_kernel_hashing_ContentHash_from_text -->|calls| fn_scx_shared_kernel_hashing_ContentHash_from_bytes
    fn_scx_shared_kernel_hashing_ContentHash_from_parts -->|calls| fn_scx_shared_kernel_hashing_ContentHash_from_bytes
    fn_scx_shared_kernel_hashing_ContentHash_from_parts -->|raises| exc_ValueError
    fn_scx_shared_kernel_hashing_LeafDigests_from_components -->|calls| fn_scx_shared_kernel_hashing_ContentHash_from_parts
    fn_scx_shared_kernel_hashing_LeafDigests_from_components -->|calls| fn_scx_shared_kernel__validation_require_trimmed_non_empty
    fn_scx_shared_kernel_identifiers_DomainProfileId___post_init -->|raises| exc_ValueError
    fn_scx_shared_kernel_quarantine_QuarantineRecord___post_init -->|calls| fn_scx_shared_kernel__validation_require_aware_datetime
    fn_scx_shared_kernel_quarantine_QuarantineRecord___post_init -->|calls| fn_scx_shared_kernel__validation_require_trimmed_non_empty
    fn_scx_shared_kernel_result_Ok_unwrap_err -->|raises| exc_ValueError
    fn_scx_shared_kernel_result_Err_unwrap -->|raises| exc_ValueError
```

## Zoom 4 — Deep Clickable Symbol Atlas

### [src/scx/config.py](../../../src/scx/config.py)

Context: `config` | Layer: `config` | LOC: `44`

> Centralized fail-fast operational settings for SCX.

* **External imports:** `pathlib`, `pydantic_settings`, `typing`

<details open>
<summary><strong>class SCXSettings(BaseSettings)</strong> <code>settings</code> <code>L14-L44</code></summary>

Source: [SCXSettings (L14-L44)](../../../src/scx/config.py#L14-L44)

> Root operational configuration backed by `pydantic_settings.BaseSettings`.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`environment`](../../../src/scx/config.py#L39) | `Literal['development', 'staging', 'production', 'test']` | `'development'` | Target deployment environment (`development`, `staging`, `production`, or `test`). |
| [`log_level`](../../../src/scx/config.py#L40) | `Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']` | `'INFO'` | Root logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`). |
| [`profiles_dir`](../../../src/scx/config.py#L41) | `Path` | `Path('profiles')` | Directory containing domain profile definitions. |
| [`packs_dir`](../../../src/scx/config.py#L42) | `Path` | `Path('packs')` | Directory containing compiled knowledge packs. |
| [`prompts_dir`](../../../src/scx/config.py#L43) | `Path` | `Path('prompts')` | Directory containing versioned prompt templates. |
| [`data_dir`](../../../src/scx/config.py#L44) | `Path` | `Path('data')` | Root directory for isolated domain data workspaces. |

</details>

### [src/scx/shared_kernel/_validation.py](../../../src/scx/shared_kernel/_validation.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `37`

> Internal pure validation helpers shared across shared_kernel value objects.

* **External imports:** `__future__`, `datetime`

#### Module Functions

* [`def require_trimmed_non_empty(value: str, field_name: str) -> None`](../../../src/scx/shared_kernel/_validation.py#L8-L21) (`L8-L21`, `CC=3`)
  * **Doc:** Validate that a string is non-empty and has no leading or trailing whitespace.
  * **Args:** `value`: Candidate string to validate.; `field_name`: Logical field name included in the error message.
  * **Doc Raises:** `ValueError`: If the string is empty, whitespace-only, or padded with whitespace.
  * **Calls:** `ValueError`, `value.strip`
  * **Raises:** `ValueError(f'{field_name} must be a non-empty trimmed string')`
  * **Comments:** Reject empty strings or leading/trailing whitespace padding
* [`def require_aware_datetime(value: datetime, field_name: str) -> None`](../../../src/scx/shared_kernel/_validation.py#L24-L37) (`L24-L37`, `CC=3`)
  * **Doc:** Validate that a datetime carries a non-null timezone offset.
  * **Args:** `value`: Candidate datetime to validate.; `field_name`: Logical field name included in the error message.
  * **Doc Raises:** `ValueError`: If tzinfo is missing or utcoffset() returns None.
  * **Calls:** `ValueError`, `value.utcoffset`
  * **Raises:** `ValueError(f'{field_name} must be timezone-aware')`
  * **Comments:** Require an explicit timezone offset so timestamps remain unambiguous across zones

### [src/scx/shared_kernel/events.py](../../../src/scx/shared_kernel/events.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `68`

> Immutable cross-context event envelope value object.

* **Internal imports:** `scx.shared_kernel._validation`
* **External imports:** `__future__`, `dataclasses`, `datetime`, `re`
* **Mapped tests:** [test_events.py](../../../tests/unit/shared_kernel/test_events.py) (`8` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)
* **Constants:** [`_SCHEMA_VERSION_RE`](../../../src/scx/shared_kernel/events.py#L16)

<details open>
<summary><strong>class EventEnvelope[T]</strong> <code>dataclass</code> <code>L20-L68</code></summary>

Source: [EventEnvelope (L20-L68)](../../../src/scx/shared_kernel/events.py#L20-L68) `@dataclass(frozen=True, slots=True)`

> Immutable metadata wrapper for typed cross-context domain and integration events.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`event_id`](../../../src/scx/shared_kernel/events.py#L38) | `str` | required | Non-empty trimmed unique identifier for the event instance. |
| [`event_type`](../../../src/scx/shared_kernel/events.py#L39) | `str` | required | Non-empty trimmed logical event name. |
| [`schema_version`](../../../src/scx/shared_kernel/events.py#L40) | `str` | required | ASCII SemVer string in major.minor or major.minor.patch form. |
| [`occurred_at`](../../../src/scx/shared_kernel/events.py#L41) | `datetime` | required | Timezone-aware timestamp when the event occurred. |
| [`trace_id`](../../../src/scx/shared_kernel/events.py#L42) | `str` | required | Non-empty trimmed correlation identifier for distributed tracing. |
| [`idempotency_key`](../../../src/scx/shared_kernel/events.py#L43) | `str` | required | Non-empty trimmed key enabling safe consumer deduplication. |
| [`payload`](../../../src/scx/shared_kernel/events.py#L44) | `T` | required | Typed event payload preserved verbatim. |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/events.py#L46-L68) (`L46-L68`, `CC=2`)
  * **Doc:** Enforce all EventEnvelope metadata invariants immediately after construction.
  * **Doc Raises:** `ValueError`: If any string metadata field is blank or whitespace-padded, `schema_version` fails ASCII SemVer validation, or `occurred_at` lacks a concrete timezone offset.
  * **Calls:** `ValueError`, `_SCHEMA_VERSION_RE.fullmatch`, `require_aware_datetime`, `require_trimmed_non_empty`
  * **Raises:** `ValueError('schema_version must match ASCII major.minor or maj...)`
  * **Comments:** Validate event identity and logical type metadata; Enforce ASCII SemVer format for contract evolution safety; Require timezone-aware occurrence time for deterministic ordering; Validate correlation and idempotency keys for consumer deduplication

</details>

### [src/scx/shared_kernel/hashing.py](../../../src/scx/shared_kernel/hashing.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `169`

> Deterministic SHA-256 content hashing and leaf digest value objects.

* **Internal imports:** `scx.shared_kernel._validation`
* **External imports:** `dataclasses`, `hashlib`, `re`, `unicodedata`
* **Mapped tests:** [test_hashing.py](../../../tests/unit/shared_kernel/test_hashing.py) (`10` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)
* **Constants:** [`_HEX_64_PATTERN`](../../../src/scx/shared_kernel/hashing.py#L16)

<details open>
<summary><strong>class ContentHash</strong> <code>dataclass</code> <code>L20-L98</code></summary>

Source: [ContentHash (L20-L98)](../../../src/scx/shared_kernel/hashing.py#L20-L98) `@dataclass(frozen=True, slots=True)`

> Validated lowercase 64-character ASCII hexadecimal SHA-256 digest.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`value`](../../../src/scx/shared_kernel/hashing.py#L30) | `str` | required | Canonical 64-character lowercase ASCII SHA-256 hex digest. |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/hashing.py#L32-L41) (`L32-L41`, `CC=2`)
  * **Doc:** Enforce the 64-character lowercase ASCII hexadecimal invariant on `value`.
  * **Doc Raises:** `ValueError`: If `value` does not match `[0-9a-f]{64}` strictly in ASCII.
  * **Calls:** `ValueError`, `_HEX_64_PATTERN.fullmatch`
  * **Raises:** `ValueError('ContentHash must be 64 lowercase ASCII hexadecimal...)`
  * **Comments:** Enforce strict 64-character lowercase ASCII SHA-256 hex digest invariant
* [`def from_text(cls, text: str) -> 'ContentHash'`](../../../src/scx/shared_kernel/hashing.py#L44-L58) (`L44-L58`, `CC=1`) `@classmethod`
  * **Doc:** Hash text after NFKC Unicode normalization and UTF-8 encoding.
  * **Args:** `text`: Arbitrary Unicode string to normalize and hash.
  * **Returns:** Deterministic `ContentHash` invariant under NFKC-equivalent forms.
  * **Calls:** `ContentHash.from_bytes`, `encode`, `unicodedata.normalize`
  * **Comments:** Normalize Unicode representation so equivalent glyphs hash identically; Delegate canonical bytes to SHA-256 hashing
* [`def from_bytes(cls, data: bytes) -> 'ContentHash'`](../../../src/scx/shared_kernel/hashing.py#L61-L63) (`L61-L63`, `CC=1`) `@classmethod`
  * **Doc:** Hash raw bytes using SHA-256.
  * **Calls:** `cls`, `hashlib.sha256`, `hexdigest`
* [`def from_parts(cls, *parts: str) -> 'ContentHash'`](../../../src/scx/shared_kernel/hashing.py#L66-L94) (`L66-L94`, `CC=3`) `@classmethod`
  * **Doc:** Hash one or more text parts using injective length-prefixed framing.
  * **Args:** `*parts`: One or more text fragments to hash in sequence.
  * **Returns:** Composite `ContentHash` uniquely identifying the normalized part tuple.
  * **Doc Raises:** `ValueError`: If no parts are supplied.
  * **Calls:** `ContentHash.from_bytes`, `ValueError`, `encode`, `frames.append`, `join`, `len`, `unicodedata.normalize`
  * **Raises:** `ValueError('ContentHash.from_parts() requires at least one part')`
  * **Comments:** Reject empty part tuples to avoid ambiguous blank-input digests; Prefix each NFKC-normalized part with its UTF-8 byte length for injective framing; Compute composite SHA-256 digest over concatenated frames
* [`def __str__(self) -> str`](../../../src/scx/shared_kernel/hashing.py#L96-L98) (`L96-L98`, `CC=1`)
  * **Doc:** Return the canonical lowercase hex digest string.

</details>

<details open>
<summary><strong>class LeafDigests</strong> <code>dataclass</code> <code>L102-L169</code></summary>

Source: [LeafDigests (L102-L169)](../../../src/scx/shared_kernel/hashing.py#L102-L169) `@dataclass(frozen=True, slots=True)`

> Layer-segregated content digests for deterministic leaf recompilation.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`prose_hash`](../../../src/scx/shared_kernel/hashing.py#L117) | `ContentHash` | required | Digest of the normalized prose layer. |
| [`claims_hash`](../../../src/scx/shared_kernel/hashing.py#L118) | `ContentHash` | required | Digest of the extracted epistemic claims layer. |
| [`rdf_hash`](../../../src/scx/shared_kernel/hashing.py#L119) | `ContentHash` | required | Digest of the serialized RDF knowledge-graph layer. |
| [`leaf_hash`](../../../src/scx/shared_kernel/hashing.py#L120) | `ContentHash` | required | Composite digest over all layer digests and compiler versions. |

* **Compositions:** `prose_hash -> ContentHash`, `claims_hash -> ContentHash`, `rdf_hash -> ContentHash`, `leaf_hash -> ContentHash`

#### Methods

* [`def from_components(cls, *, prose_hash: ContentHash, claims_hash: ContentHash, rdf_hash: ContentHash, ontology_version: str, rules_version: str) -> 'LeafDigests'`](../../../src/scx/shared_kernel/hashing.py#L123-L169) (`L123-L169`, `CC=1`) `@classmethod`
  * **Doc:** Construct `LeafDigests` after validating versions and deriving `leaf_hash`.
  * **Args:** `prose_hash`: Content digest of the prose layer.; `claims_hash`: Content digest of the claims layer.; `rdf_hash`: Content digest of the RDF layer.; `ontology_version`: Non-empty trimmed ontology version identifier.; `rules_version`: Non-empty trimmed compilation rules version identifier.
  * **Returns:** Immutable `LeafDigests` whose `leaf_hash` binds all layer digests and version identifiers via injective framing.
  * **Doc Raises:** `ValueError`: If `ontology_version` or `rules_version` is empty or padded with leading/trailing whitespace.
  * **Calls:** `ContentHash.from_parts`, `cls`, `require_trimmed_non_empty`
  * **Comments:** Validate ontology and rules versions before deriving the composite digest; Derive layer-segregated leaf_hash via injective length-prefixed framing; Construct immutable LeafDigests value object

</details>

### [src/scx/shared_kernel/identifiers.py](../../../src/scx/shared_kernel/identifiers.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `41`

> Filesystem-safe domain namespace identifier value objects.

* **External imports:** `dataclasses`, `re`
* **Mapped tests:** [test_identifiers.py](../../../tests/unit/shared_kernel/test_identifiers.py) (`4` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)
* **Constants:** [`_DOMAIN_PROFILE_ID_PATTERN`](../../../src/scx/shared_kernel/identifiers.py#L11)

<details open>
<summary><strong>class DomainProfileId</strong> <code>dataclass</code> <code>L15-L41</code></summary>

Source: [DomainProfileId (L15-L41)](../../../src/scx/shared_kernel/identifiers.py#L15-L41) `@dataclass(frozen=True, slots=True)`

> Validated lowercase ASCII slug safe for isolated `data/<x_id>/` paths.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`value`](../../../src/scx/shared_kernel/identifiers.py#L26) | `str` | required | Canonical lowercase ASCII domain profile slug (2 to 64 characters). |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/identifiers.py#L28-L37) (`L28-L37`, `CC=2`)
  * **Doc:** Enforce the strict ASCII slug invariant on `value`.
  * **Doc Raises:** `ValueError`: If `value` does not match `[a-z][a-z0-9_-]{1,63}` in ASCII.
  * **Calls:** `ValueError`, `_DOMAIN_PROFILE_ID_PATTERN.fullmatch`
  * **Raises:** `ValueError('DomainProfileId must match [a-z][a-z0-9_-]{1,63} (...)`
  * **Comments:** Enforce lowercase ASCII slug safe for isolated filesystem namespace paths
* [`def __str__(self) -> str`](../../../src/scx/shared_kernel/identifiers.py#L39-L41) (`L39-L41`, `CC=1`)
  * **Doc:** Return the canonical identifier string.

</details>

### [src/scx/shared_kernel/provenance.py](../../../src/scx/shared_kernel/provenance.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `59`

> Source authority tiers and closed provenance classification tags.

* **External imports:** `__future__`, `enum`
* **Mapped tests:** [test_provenance.py](../../../tests/unit/shared_kernel/test_provenance.py) (`5` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)

<details open>
<summary><strong>class SourceTier(IntEnum)</strong> <code>enum</code> <code>L13-L40</code></summary>

Source: [SourceTier (L13-L40)](../../../src/scx/shared_kernel/provenance.py#L13-L40)

> Epistemic authority ranking where lower integer values denote higher authority.

| Enum Member | Value |
| :--- | :--- |
| `AUTHORITATIVE` | `1` |
| `TECHNICAL` | `2` |
| `EXPLANATORY` | `3` |

#### Methods

* [`def outranks(self, other: SourceTier) -> bool`](../../../src/scx/shared_kernel/provenance.py#L29-L40) (`L29-L40`, `CC=1`)
  * **Doc:** Return whether this tier holds strictly higher epistemic authority than other.
  * **Args:** `other`: Tier to compare against.
  * **Returns:** True when this tier strictly outranks other (1 > 2 > 3).
  * **Calls:** `int`
  * **Comments:** Lower integer rank denotes strictly higher epistemic authority (1 > 2 > 3)

</details>

<details open>
<summary><strong>class ProvenanceTag(StrEnum)</strong> <code>enum</code> <code>L43-L59</code></summary>

Source: [ProvenanceTag (L43-L59)](../../../src/scx/shared_kernel/provenance.py#L43-L59)

> Closed uppercase vocabulary classifying the origin channel of an epistemic item.

| Enum Member | Value |
| :--- | :--- |
| `CORPUS` | `'CORPUS'` |
| `EXTERNAL_FETCH` | `'EXTERNAL_FETCH'` |
| `STRUCTURED_RECORD` | `'STRUCTURED_RECORD'` |
| `OPEN` | `'OPEN'` |

</details>

### [src/scx/shared_kernel/quarantine.py](../../../src/scx/shared_kernel/quarantine.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `53`

> Immutable quarantine record value object for gate rejection auditing.

* **Internal imports:** `scx.shared_kernel._validation`
* **External imports:** `__future__`, `dataclasses`, `datetime`
* **Mapped tests:** [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests), [test_quarantine.py](../../../tests/unit/shared_kernel/test_quarantine.py) (`7` tests)

<details open>
<summary><strong>class QuarantineRecord</strong> <code>dataclass</code> <code>L17-L53</code></summary>

Source: [QuarantineRecord (L17-L53)](../../../src/scx/shared_kernel/quarantine.py#L17-L53) `@dataclass(frozen=True, slots=True)`

> Immutable record describing an artifact rejected by a validation or policy gate.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`gate_name`](../../../src/scx/shared_kernel/quarantine.py#L32) | `str` | required | Non-empty trimmed name of the gate that quarantined the artifact. |
| [`artifact_id`](../../../src/scx/shared_kernel/quarantine.py#L33) | `str` | required | Non-empty trimmed identifier of the quarantined artifact. |
| [`reason_code`](../../../src/scx/shared_kernel/quarantine.py#L34) | `str` | required | Non-empty trimmed machine-readable rejection code. |
| [`details`](../../../src/scx/shared_kernel/quarantine.py#L35) | `str` | required | Non-empty trimmed human-readable explanation of the rejection. |
| [`recorded_at`](../../../src/scx/shared_kernel/quarantine.py#L36) | `datetime` | required | Timezone-aware timestamp when the quarantine record was created. |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/quarantine.py#L38-L53) (`L38-L53`, `CC=1`)
  * **Doc:** Enforce trimmed audit metadata and timezone-aware timestamp invariants.
  * **Doc Raises:** `ValueError`: If any string audit field is blank or whitespace-padded, or if `recorded_at` lacks a concrete timezone offset.
  * **Calls:** `require_aware_datetime`, `require_trimmed_non_empty`
  * **Comments:** Validate trimmed gate, artifact, and rejection metadata fields; Require timezone-aware quarantine timestamp for audit ordering

</details>

### [src/scx/shared_kernel/result.py](../../../src/scx/shared_kernel/result.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `112`

> Zero-dependency typed `Result[T, E]` error algebra for SCX.

* **External imports:** `collections`, `dataclasses`, `typing`
* **Mapped tests:** [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests), [test_result.py](../../../tests/unit/shared_kernel/test_result.py) (`7` tests)
* **Type alias:** [`type Result = Ok[T] | Err[E]`](../../../src/scx/shared_kernel/result.py#L112)

<details open>
<summary><strong>class Ok[T]</strong> <code>dataclass</code> <code>L15-L60</code></summary>

Source: [Ok (L15-L60)](../../../src/scx/shared_kernel/result.py#L15-L60) `@dataclass(frozen=True, slots=True)`

> Success variant of `Result[T, E]` carrying a typed value.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`value`](../../../src/scx/shared_kernel/result.py#L25) | `T` | required | Wrapped success payload of type `T`. |

#### Methods

* [`def is_ok(self) -> bool`](../../../src/scx/shared_kernel/result.py#L27-L29) (`L27-L29`, `CC=1`)
  * **Doc:** Return True because this variant represents success.
* [`def is_err(self) -> bool`](../../../src/scx/shared_kernel/result.py#L31-L33) (`L31-L33`, `CC=1`)
  * **Doc:** Return False because this variant represents success.
* [`def unwrap(self) -> T`](../../../src/scx/shared_kernel/result.py#L35-L37) (`L35-L37`, `CC=1`)
  * **Doc:** Return the wrapped success value.
* [`def unwrap_err(self) -> Never`](../../../src/scx/shared_kernel/result.py#L39-L45) (`L39-L45`, `CC=1`)
  * **Doc:** Raise `ValueError` unconditionally because an `Ok` variant holds no error.
  * **Doc Raises:** `ValueError`: Always raised with a representation of the wrapped value.
  * **Calls:** `ValueError`
  * **Raises:** `ValueError(f'Called unwrap_err() on Ok({self.value!r})')`
* [`def map[U](self, fn: Callable[[T], U]) -> 'Ok[U]'`](../../../src/scx/shared_kernel/result.py#L47-L56) (`L47-L56`, `CC=1`)
  * **Doc:** Apply `fn` to the wrapped value and return a new `Ok` variant.
  * **Args:** `fn`: Pure transformation function receiving `self.value`.
  * **Returns:** New `Ok[U]` wrapping `fn(self.value)`.
  * **Calls:** `Ok`, `fn`
* [`def map_err[F](self, fn: Callable[[Never], F]) -> 'Ok[T]'`](../../../src/scx/shared_kernel/result.py#L58-L60) (`L58-L60`, `CC=1`)
  * **Doc:** Return self unchanged without invoking fn.

</details>

<details open>
<summary><strong>class Err[E]</strong> <code>dataclass</code> <code>L64-L109</code></summary>

Source: [Err (L64-L109)](../../../src/scx/shared_kernel/result.py#L64-L109) `@dataclass(frozen=True, slots=True)`

> Failure variant of `Result[T, E]` carrying a typed error.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`error`](../../../src/scx/shared_kernel/result.py#L74) | `E` | required | Wrapped domain or infrastructure error of type `E`. |

#### Methods

* [`def is_ok(self) -> bool`](../../../src/scx/shared_kernel/result.py#L76-L78) (`L76-L78`, `CC=1`)
  * **Doc:** Return False because this variant represents failure.
* [`def is_err(self) -> bool`](../../../src/scx/shared_kernel/result.py#L80-L82) (`L80-L82`, `CC=1`)
  * **Doc:** Return True because this variant represents failure.
* [`def unwrap(self) -> Never`](../../../src/scx/shared_kernel/result.py#L84-L90) (`L84-L90`, `CC=1`)
  * **Doc:** Raise `ValueError` unconditionally because an `Err` variant holds no value.
  * **Doc Raises:** `ValueError`: Always raised with a representation of the wrapped error.
  * **Calls:** `ValueError`
  * **Raises:** `ValueError(f'Called unwrap() on Err({self.error!r})')`
* [`def unwrap_err(self) -> E`](../../../src/scx/shared_kernel/result.py#L92-L94) (`L92-L94`, `CC=1`)
  * **Doc:** Return the wrapped error value.
* [`def map[U](self, fn: Callable[[Never], U]) -> 'Err[E]'`](../../../src/scx/shared_kernel/result.py#L96-L98) (`L96-L98`, `CC=1`)
  * **Doc:** Return self unchanged without invoking fn.
* [`def map_err[F](self, fn: Callable[[E], F]) -> 'Err[F]'`](../../../src/scx/shared_kernel/result.py#L100-L109) (`L100-L109`, `CC=1`)
  * **Doc:** Apply `fn` to the wrapped error and return a new `Err` variant.
  * **Args:** `fn`: Pure error transformation function receiving `self.error`.
  * **Returns:** New `Err[F]` wrapping `fn(self.error)`.
  * **Calls:** `Err`, `fn`

</details>
