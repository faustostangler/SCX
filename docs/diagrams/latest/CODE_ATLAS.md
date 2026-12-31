# SCX Latest 4-Zoom Code Atlas (`613aeba`)

Modules: `55` (`8` populated) | LOC: `513` | Classes: `10` | Methods: `23` | Functions: `2` | Tests: `49`

## Zoom 0 — Strategic Hub-and-Spoke View

![Zoom 0 — Strategic Hub-and-Spoke View](images/01_strategic_contexts.jpg)

Vector image: [01_strategic_contexts.svg](images/01_strategic_contexts.svg)

<details>
<summary>Mermaid source</summary>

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
        ctx_shared_kernel["<b>shared_kernel</b><br/><span style='font-size:11px;opacity:0.78'>8 files • 9c 2fn 23m • 341 LOC</span>"]:::kernel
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
        ctx_config["<b>config</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 1c 0fn 0m • 24 LOC</span>"]:::runtime
        ctx_presentation["<b>presentation</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 0c 0fn 0m • 3 LOC</span>"]:::stub
        ctx_scx["<b>scx</b><br/><span style='font-size:11px;opacity:0.78'>1 files • 0c 0fn 0m • 9 LOC</span>"]:::stub
    end
```

</details>

## Zoom 1 — Module & Dependency Graph

![Zoom 1 — Module & Dependency Graph](images/02_dependencies.jpg)

Vector image: [02_dependencies.svg](images/02_dependencies.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    classDef populated fill:#e0f2fe,stroke:#3b82f6,color:#0f172a
    classDef kernel fill:#fef3c7,stroke:#f59e0b,color:#451a03
    classDef stub fill:#f8fafc,stroke:#94a3b8,stroke-dasharray:4 3,color:#475569
    subgraph grp_config["config"]
        mod_scx_config["<b>config</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 24 LOC</span>"]:::populated
    end
    subgraph grp_shared_kernel["shared_kernel"]
        mod_scx_shared_kernel__validation["<b>shared_kernel._validation</b><br/><span style='font-size:11px;opacity:0.78'>0c / 2f / 0t • 33 LOC</span>"]:::kernel
        mod_scx_shared_kernel_events["<b>shared_kernel.events</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 43 LOC</span>"]:::kernel
        mod_scx_shared_kernel_hashing["<b>shared_kernel.hashing</b><br/><span style='font-size:11px;opacity:0.78'>2c / 0f / 0t • 85 LOC</span>"]:::kernel
        mod_scx_shared_kernel_identifiers["<b>shared_kernel.identifiers</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 22 LOC</span>"]:::kernel
        mod_scx_shared_kernel_provenance["<b>shared_kernel.provenance</b><br/><span style='font-size:11px;opacity:0.78'>2c / 0f / 0t • 33 LOC</span>"]:::kernel
        mod_scx_shared_kernel_quarantine["<b>shared_kernel.quarantine</b><br/><span style='font-size:11px;opacity:0.78'>1c / 0f / 0t • 34 LOC</span>"]:::kernel
        mod_scx_shared_kernel_result["<b>shared_kernel.result</b><br/><span style='font-size:11px;opacity:0.78'>2c / 0f / 1t • 70 LOC</span>"]:::kernel
    end
    mod_scx_shared_kernel_events --> mod_scx_shared_kernel__validation
    mod_scx_shared_kernel_hashing --> mod_scx_shared_kernel__validation
    mod_scx_shared_kernel_quarantine --> mod_scx_shared_kernel__validation
```

</details>

## Zoom 2 — Classes, Fields, Enums & Compositions

![Zoom 2 — Classes, Fields, Enums & Compositions](images/03_classes.jpg)

Vector image: [03_classes.svg](images/03_classes.svg)

<details>
<summary>Mermaid source</summary>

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

</details>

## Zoom 3 — Behavioral Call Graph & Raised Exceptions

![Zoom 3 — Behavioral Call Graph & Raised Exceptions](images/04_behavior_calls.jpg)

Vector image: [04_behavior_calls.svg](images/04_behavior_calls.svg)

<details>
<summary>Mermaid source</summary>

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
        fn_scx_shared_kernel_events_EventEnvelope___post_init["<b>EventEnvelope.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=2</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_hashing["shared_kernel.hashing"]
        fn_scx_shared_kernel_hashing_ContentHash___post_init["<b>ContentHash.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=2 • Validate that value is strictly...</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash_from_text["<b>ContentHash.from_text()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Hash text after NFKC Unicode nor...</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash_from_bytes["<b>ContentHash.from_bytes()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Hash raw bytes using SHA-256.</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash_from_parts["<b>ContentHash.from_parts()</b><br/><span style='font-size:11px;opacity:0.78'>CC=3 • Hash one or more text parts usin...</span>"]:::callable
        fn_scx_shared_kernel_hashing_ContentHash___str["<b>ContentHash.__str__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the canonical lowercase h...</span>"]:::callable
        fn_scx_shared_kernel_hashing_LeafDigests_from_components["<b>LeafDigests.from_components()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Construct LeafDigests after vali...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_identifiers["shared_kernel.identifiers"]
        fn_scx_shared_kernel_identifiers_DomainProfileId___post_init["<b>DomainProfileId.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=2 • Validate that value matches [a-z...</span>"]:::callable
        fn_scx_shared_kernel_identifiers_DomainProfileId___str["<b>DomainProfileId.__str__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the canonical identifier...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_provenance["shared_kernel.provenance"]
        fn_scx_shared_kernel_provenance_SourceTier_outranks["<b>SourceTier.outranks()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return whether this tier holds s...</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_quarantine["shared_kernel.quarantine"]
        fn_scx_shared_kernel_quarantine_QuarantineRecord___post_init["<b>QuarantineRecord.__post_init__()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1</span>"]:::callable
    end
    subgraph bg_scx_shared_kernel_result["shared_kernel.result"]
        fn_scx_shared_kernel_result_Ok_is_ok["<b>Ok.is_ok()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return True because this variant...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_is_err["<b>Ok.is_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return False because this varian...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_unwrap["<b>Ok.unwrap()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return the wrapped success value.</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_unwrap_err["<b>Ok.unwrap_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Raise ValueError because an Ok v...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_map["<b>Ok.map()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Apply fn to the wrapped value an...</span>"]:::callable
        fn_scx_shared_kernel_result_Ok_map_err["<b>Ok.map_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return self unchanged without in...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_is_ok["<b>Err.is_ok()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return False because this varian...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_is_err["<b>Err.is_err()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Return True because this variant...</span>"]:::callable
        fn_scx_shared_kernel_result_Err_unwrap["<b>Err.unwrap()</b><br/><span style='font-size:11px;opacity:0.78'>CC=1 • Raise ValueError because an Err...</span>"]:::callable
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

</details>

## Zoom 4 — Deep Clickable Symbol Atlas

### [src/scx/config.py](../../../src/scx/config.py)

Context: `config` | Layer: `config` | LOC: `24`

> Centralized fail-fast application settings (pydantic-settings).

* **External imports:** `pathlib`, `pydantic_settings`, `typing`

<details open>
<summary><strong>class SCXSettings(BaseSettings)</strong> <code>settings</code> <code>L9-L24</code></summary>

Source: [SCXSettings (L9-L24)](../../../src/scx/config.py#L9-L24)

> Root operational configuration loaded from environment variables and `.env`.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`environment`](../../../src/scx/config.py#L19) | `Literal['development', 'staging', 'production', 'test']` | `'development'` | none |
| [`log_level`](../../../src/scx/config.py#L20) | `Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']` | `'INFO'` | none |
| [`profiles_dir`](../../../src/scx/config.py#L21) | `Path` | `Path('profiles')` | none |
| [`packs_dir`](../../../src/scx/config.py#L22) | `Path` | `Path('packs')` | none |
| [`prompts_dir`](../../../src/scx/config.py#L23) | `Path` | `Path('prompts')` | none |
| [`data_dir`](../../../src/scx/config.py#L24) | `Path` | `Path('data')` | none |

</details>

### [src/scx/shared_kernel/_validation.py](../../../src/scx/shared_kernel/_validation.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `33`

> Internal pure validation helpers shared across shared_kernel value objects.

* **External imports:** `__future__`, `datetime`

#### Module Functions

* [`def require_trimmed_non_empty(value: str, field_name: str) -> None`](../../../src/scx/shared_kernel/_validation.py#L8-L19) (`L8-L19`, `CC=3`)
  * **Doc:** Validate that a string is non-empty and has no leading or trailing whitespace.
  * **Args:** `value`: Candidate string to validate.; `field_name`: Logical field name included in the error message.
  * **Doc Raises:** `ValueError`: If the string is empty, whitespace-only, or padded with whitespace.
  * **Calls:** `ValueError`, `value.strip`
  * **Raises:** `ValueError(f'{field_name} must be a non-empty trimmed string')`
* [`def require_aware_datetime(value: datetime, field_name: str) -> None`](../../../src/scx/shared_kernel/_validation.py#L22-L33) (`L22-L33`, `CC=3`)
  * **Doc:** Validate that a datetime carries a non-null timezone offset.
  * **Args:** `value`: Candidate datetime to validate.; `field_name`: Logical field name included in the error message.
  * **Doc Raises:** `ValueError`: If tzinfo is missing or utcoffset() returns None.
  * **Calls:** `ValueError`, `value.utcoffset`
  * **Raises:** `ValueError(f'{field_name} must be timezone-aware')`

### [src/scx/shared_kernel/events.py](../../../src/scx/shared_kernel/events.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `43`

> Immutable cross-context event envelope value object.

* **Internal imports:** `scx.shared_kernel._validation`
* **External imports:** `__future__`, `dataclasses`, `datetime`, `re`
* **Mapped tests:** [test_events.py](../../../tests/unit/shared_kernel/test_events.py) (`8` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)
* **Constants:** [`_SCHEMA_VERSION_RE`](../../../src/scx/shared_kernel/events.py#L11)

<details open>
<summary><strong>class EventEnvelope[T]</strong> <code>dataclass</code> <code>L15-L43</code></summary>

Source: [EventEnvelope (L15-L43)](../../../src/scx/shared_kernel/events.py#L15-L43) `@dataclass(frozen=True, slots=True)`

> Immutable metadata wrapper for typed cross-context domain and integration events.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`event_id`](../../../src/scx/shared_kernel/events.py#L28) | `str` | required | Non-empty trimmed unique identifier for the event instance. |
| [`event_type`](../../../src/scx/shared_kernel/events.py#L29) | `str` | required | Non-empty trimmed logical event name. |
| [`schema_version`](../../../src/scx/shared_kernel/events.py#L30) | `str` | required | ASCII SemVer string in major.minor or major.minor.patch form. |
| [`occurred_at`](../../../src/scx/shared_kernel/events.py#L31) | `datetime` | required | Timezone-aware timestamp when the event occurred. |
| [`trace_id`](../../../src/scx/shared_kernel/events.py#L32) | `str` | required | Non-empty trimmed correlation identifier for distributed tracing. |
| [`idempotency_key`](../../../src/scx/shared_kernel/events.py#L33) | `str` | required | Non-empty trimmed key enabling safe consumer deduplication. |
| [`payload`](../../../src/scx/shared_kernel/events.py#L34) | `T` | required | Typed event payload preserved verbatim. |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/events.py#L36-L43) (`L36-L43`, `CC=2`)
  * **Calls:** `ValueError`, `_SCHEMA_VERSION_RE.fullmatch`, `require_aware_datetime`, `require_trimmed_non_empty`
  * **Raises:** `ValueError('schema_version must match ASCII major.minor or maj...)`

</details>

### [src/scx/shared_kernel/hashing.py](../../../src/scx/shared_kernel/hashing.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `85`

> Deterministic SHA-256 content hashing and leaf digest value objects.

* **Internal imports:** `scx.shared_kernel._validation`
* **External imports:** `dataclasses`, `hashlib`, `re`, `unicodedata`
* **Mapped tests:** [test_hashing.py](../../../tests/unit/shared_kernel/test_hashing.py) (`10` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)
* **Constants:** [`_HEX_64_PATTERN`](../../../src/scx/shared_kernel/hashing.py#L10)

<details open>
<summary><strong>class ContentHash</strong> <code>dataclass</code> <code>L14-L48</code></summary>

Source: [ContentHash (L14-L48)](../../../src/scx/shared_kernel/hashing.py#L14-L48) `@dataclass(frozen=True, slots=True)`

> Validated lowercase 64-character ASCII hexadecimal SHA-256 digest.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`value`](../../../src/scx/shared_kernel/hashing.py#L17) | `str` | required | none |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/hashing.py#L19-L22) (`L19-L22`, `CC=2`)
  * **Doc:** Validate that value is strictly 64 lowercase ASCII hex characters.
  * **Calls:** `ValueError`, `_HEX_64_PATTERN.fullmatch`
  * **Raises:** `ValueError('ContentHash must be 64 lowercase ASCII hexadecimal...)`
* [`def from_text(cls, text: str) -> 'ContentHash'`](../../../src/scx/shared_kernel/hashing.py#L25-L28) (`L25-L28`, `CC=1`) `@classmethod`
  * **Doc:** Hash text after NFKC Unicode normalization and UTF-8 encoding.
  * **Calls:** `ContentHash.from_bytes`, `encode`, `unicodedata.normalize`
* [`def from_bytes(cls, data: bytes) -> 'ContentHash'`](../../../src/scx/shared_kernel/hashing.py#L31-L33) (`L31-L33`, `CC=1`) `@classmethod`
  * **Doc:** Hash raw bytes using SHA-256.
  * **Calls:** `cls`, `hashlib.sha256`, `hexdigest`
* [`def from_parts(cls, *parts: str) -> 'ContentHash'`](../../../src/scx/shared_kernel/hashing.py#L36-L44) (`L36-L44`, `CC=3`) `@classmethod`
  * **Doc:** Hash one or more text parts using injective length-prefixed framing.
  * **Calls:** `ContentHash.from_bytes`, `ValueError`, `encode`, `frames.append`, `join`, `len`, `unicodedata.normalize`
  * **Raises:** `ValueError('ContentHash.from_parts() requires at least one part')`
* [`def __str__(self) -> str`](../../../src/scx/shared_kernel/hashing.py#L46-L48) (`L46-L48`, `CC=1`)
  * **Doc:** Return the canonical lowercase hex digest string.

</details>

<details open>
<summary><strong>class LeafDigests</strong> <code>dataclass</code> <code>L52-L85</code></summary>

Source: [LeafDigests (L52-L85)](../../../src/scx/shared_kernel/hashing.py#L52-L85) `@dataclass(frozen=True, slots=True)`

> Layer-segregated content digests for deterministic leaf recompilation.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`prose_hash`](../../../src/scx/shared_kernel/hashing.py#L55) | `ContentHash` | required | none |
| [`claims_hash`](../../../src/scx/shared_kernel/hashing.py#L56) | `ContentHash` | required | none |
| [`rdf_hash`](../../../src/scx/shared_kernel/hashing.py#L57) | `ContentHash` | required | none |
| [`leaf_hash`](../../../src/scx/shared_kernel/hashing.py#L58) | `ContentHash` | required | none |

* **Compositions:** `prose_hash -> ContentHash`, `claims_hash -> ContentHash`, `rdf_hash -> ContentHash`, `leaf_hash -> ContentHash`

#### Methods

* [`def from_components(cls, *, prose_hash: ContentHash, claims_hash: ContentHash, rdf_hash: ContentHash, ontology_version: str, rules_version: str) -> 'LeafDigests'`](../../../src/scx/shared_kernel/hashing.py#L61-L85) (`L61-L85`, `CC=1`) `@classmethod`
  * **Doc:** Construct LeafDigests after validating versions and deriving leaf_hash.
  * **Calls:** `ContentHash.from_parts`, `cls`, `require_trimmed_non_empty`

</details>

### [src/scx/shared_kernel/identifiers.py](../../../src/scx/shared_kernel/identifiers.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `22`

> Filesystem-safe domain namespace identifier value objects.

* **External imports:** `dataclasses`, `re`
* **Mapped tests:** [test_identifiers.py](../../../tests/unit/shared_kernel/test_identifiers.py) (`4` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)
* **Constants:** [`_DOMAIN_PROFILE_ID_PATTERN`](../../../src/scx/shared_kernel/identifiers.py#L6)

<details open>
<summary><strong>class DomainProfileId</strong> <code>dataclass</code> <code>L10-L22</code></summary>

Source: [DomainProfileId (L10-L22)](../../../src/scx/shared_kernel/identifiers.py#L10-L22) `@dataclass(frozen=True, slots=True)`

> Validated lowercase ASCII slug safe for isolated data/<x_id>/ paths.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`value`](../../../src/scx/shared_kernel/identifiers.py#L13) | `str` | required | none |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/identifiers.py#L15-L18) (`L15-L18`, `CC=2`)
  * **Doc:** Validate that value matches [a-z][a-z0-9_-]{1,63} strictly in ASCII.
  * **Calls:** `ValueError`, `_DOMAIN_PROFILE_ID_PATTERN.fullmatch`
  * **Raises:** `ValueError('DomainProfileId must match [a-z][a-z0-9_-]{1,63} (...)`
* [`def __str__(self) -> str`](../../../src/scx/shared_kernel/identifiers.py#L20-L22) (`L20-L22`, `CC=1`)
  * **Doc:** Return the canonical identifier string.

</details>

### [src/scx/shared_kernel/provenance.py](../../../src/scx/shared_kernel/provenance.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `33`

> Source authority tiers and closed provenance classification tags.

* **External imports:** `__future__`, `enum`
* **Mapped tests:** [test_provenance.py](../../../tests/unit/shared_kernel/test_provenance.py) (`5` tests), [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests)

<details open>
<summary><strong>class SourceTier(IntEnum)</strong> <code>enum</code> <code>L8-L24</code></summary>

Source: [SourceTier (L8-L24)](../../../src/scx/shared_kernel/provenance.py#L8-L24)

> Epistemic authority ranking where lower integer values denote higher authority.

| Enum Member | Value |
| :--- | :--- |
| `AUTHORITATIVE` | `1` |
| `TECHNICAL` | `2` |
| `EXPLANATORY` | `3` |

#### Methods

* [`def outranks(self, other: SourceTier) -> bool`](../../../src/scx/shared_kernel/provenance.py#L15-L24) (`L15-L24`, `CC=1`)
  * **Doc:** Return whether this tier holds strictly higher epistemic authority than other.
  * **Args:** `other`: Tier to compare against.
  * **Returns:** True when this tier strictly outranks other (1 > 2 > 3).
  * **Calls:** `int`

</details>

<details open>
<summary><strong>class ProvenanceTag(StrEnum)</strong> <code>enum</code> <code>L27-L33</code></summary>

Source: [ProvenanceTag (L27-L33)](../../../src/scx/shared_kernel/provenance.py#L27-L33)

> Closed vocabulary classifying the origin channel of an epistemic item.

| Enum Member | Value |
| :--- | :--- |
| `CORPUS` | `'CORPUS'` |
| `EXTERNAL_FETCH` | `'EXTERNAL_FETCH'` |
| `STRUCTURED_RECORD` | `'STRUCTURED_RECORD'` |
| `OPEN` | `'OPEN'` |

</details>

### [src/scx/shared_kernel/quarantine.py](../../../src/scx/shared_kernel/quarantine.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `34`

> Immutable quarantine record value object for gate rejection auditing.

* **Internal imports:** `scx.shared_kernel._validation`
* **External imports:** `__future__`, `dataclasses`, `datetime`
* **Mapped tests:** [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests), [test_quarantine.py](../../../tests/unit/shared_kernel/test_quarantine.py) (`7` tests)

<details open>
<summary><strong>class QuarantineRecord</strong> <code>dataclass</code> <code>L12-L34</code></summary>

Source: [QuarantineRecord (L12-L34)](../../../src/scx/shared_kernel/quarantine.py#L12-L34) `@dataclass(frozen=True, slots=True)`

> Immutable record describing an artifact rejected by a validation or policy gate.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`gate_name`](../../../src/scx/shared_kernel/quarantine.py#L23) | `str` | required | Non-empty trimmed name of the gate that quarantined the artifact. |
| [`artifact_id`](../../../src/scx/shared_kernel/quarantine.py#L24) | `str` | required | Non-empty trimmed identifier of the quarantined artifact. |
| [`reason_code`](../../../src/scx/shared_kernel/quarantine.py#L25) | `str` | required | Non-empty trimmed machine-readable rejection code. |
| [`details`](../../../src/scx/shared_kernel/quarantine.py#L26) | `str` | required | Non-empty trimmed human-readable explanation of the rejection. |
| [`recorded_at`](../../../src/scx/shared_kernel/quarantine.py#L27) | `datetime` | required | Timezone-aware timestamp when the quarantine record was created. |

#### Methods

* [`def __post_init__(self) -> None`](../../../src/scx/shared_kernel/quarantine.py#L29-L34) (`L29-L34`, `CC=1`)
  * **Calls:** `require_aware_datetime`, `require_trimmed_non_empty`

</details>

### [src/scx/shared_kernel/result.py](../../../src/scx/shared_kernel/result.py)

Context: `shared_kernel` | Layer: `shared_kernel` | LOC: `70`

> Zero-dependency typed Result[T, E] error algebra for SCX.

* **External imports:** `collections`, `dataclasses`, `typing`
* **Mapped tests:** [test_public_api.py](../../../tests/unit/shared_kernel/test_public_api.py) (`3` tests), [test_result.py](../../../tests/unit/shared_kernel/test_result.py) (`7` tests)
* **Type alias:** [`type Result = Ok[T] | Err[E]`](../../../src/scx/shared_kernel/result.py#L70)

<details open>
<summary><strong>class Ok[T]</strong> <code>dataclass</code> <code>L9-L36</code></summary>

Source: [Ok (L9-L36)](../../../src/scx/shared_kernel/result.py#L9-L36) `@dataclass(frozen=True, slots=True)`

> Success variant carrying a typed value.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`value`](../../../src/scx/shared_kernel/result.py#L12) | `T` | required | none |

#### Methods

* [`def is_ok(self) -> bool`](../../../src/scx/shared_kernel/result.py#L14-L16) (`L14-L16`, `CC=1`)
  * **Doc:** Return True because this variant represents success.
* [`def is_err(self) -> bool`](../../../src/scx/shared_kernel/result.py#L18-L20) (`L18-L20`, `CC=1`)
  * **Doc:** Return False because this variant represents success.
* [`def unwrap(self) -> T`](../../../src/scx/shared_kernel/result.py#L22-L24) (`L22-L24`, `CC=1`)
  * **Doc:** Return the wrapped success value.
* [`def unwrap_err(self) -> Never`](../../../src/scx/shared_kernel/result.py#L26-L28) (`L26-L28`, `CC=1`)
  * **Doc:** Raise ValueError because an Ok variant holds no error.
  * **Calls:** `ValueError`
  * **Raises:** `ValueError(f'Called unwrap_err() on Ok({self.value!r})')`
* [`def map[U](self, fn: Callable[[T], U]) -> 'Ok[U]'`](../../../src/scx/shared_kernel/result.py#L30-L32) (`L30-L32`, `CC=1`)
  * **Doc:** Apply fn to the wrapped value and return a new Ok.
  * **Calls:** `Ok`, `fn`
* [`def map_err[F](self, fn: Callable[[Never], F]) -> 'Ok[T]'`](../../../src/scx/shared_kernel/result.py#L34-L36) (`L34-L36`, `CC=1`)
  * **Doc:** Return self unchanged without invoking fn.

</details>

<details open>
<summary><strong>class Err[E]</strong> <code>dataclass</code> <code>L40-L67</code></summary>

Source: [Err (L40-L67)](../../../src/scx/shared_kernel/result.py#L40-L67) `@dataclass(frozen=True, slots=True)`

> Failure variant carrying a typed error.

| Field | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| [`error`](../../../src/scx/shared_kernel/result.py#L43) | `E` | required | none |

#### Methods

* [`def is_ok(self) -> bool`](../../../src/scx/shared_kernel/result.py#L45-L47) (`L45-L47`, `CC=1`)
  * **Doc:** Return False because this variant represents failure.
* [`def is_err(self) -> bool`](../../../src/scx/shared_kernel/result.py#L49-L51) (`L49-L51`, `CC=1`)
  * **Doc:** Return True because this variant represents failure.
* [`def unwrap(self) -> Never`](../../../src/scx/shared_kernel/result.py#L53-L55) (`L53-L55`, `CC=1`)
  * **Doc:** Raise ValueError because an Err variant holds no success value.
  * **Calls:** `ValueError`
  * **Raises:** `ValueError(f'Called unwrap() on Err({self.error!r})')`
* [`def unwrap_err(self) -> E`](../../../src/scx/shared_kernel/result.py#L57-L59) (`L57-L59`, `CC=1`)
  * **Doc:** Return the wrapped error value.
* [`def map[U](self, fn: Callable[[Never], U]) -> 'Err[E]'`](../../../src/scx/shared_kernel/result.py#L61-L63) (`L61-L63`, `CC=1`)
  * **Doc:** Return self unchanged without invoking fn.
* [`def map_err[F](self, fn: Callable[[E], F]) -> 'Err[F]'`](../../../src/scx/shared_kernel/result.py#L65-L67) (`L65-L67`, `CC=1`)
  * **Doc:** Apply fn to the wrapped error and return a new Err.
  * **Calls:** `Err`, `fn`

</details>
