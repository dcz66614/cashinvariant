# CashInvariant v1 wire contracts

The JSON schemas are [events-v1.schema.json](../schemas/events-v1.schema.json) and
[report-v1.schema.json](../schemas/report-v1.schema.json). Their Pydantic models
use strict types and reject unknown fields at every level. Wire objects use the
key `schema`. In Python the models expose that value as `schema_version`.

## Event stream

The root requires `schema` = `cashinvariant.events/v1`, `account`, `coverage`,
and an array of `events`.

| Account field | Format |
| --- | --- |
| `account_id` | Nonempty string |
| `mode` | `CASH_LONG_ONLY` |
| `currency` | Three uppercase ASCII letters identifying the settlement currency |
| `currency_exponent` | Integer from 0 to 18 |
| `rounding` | `ROUND_HALF_EVEN` or `ROUND_HALF_UP`. Declare `ROUND_HALF_EVEN` for the default policy. |
| `opening_cash_minor` | Integer in settlement minor units |
| `opening_positions` | Object mapping nonempty instrument identifiers to decimal strings |

Coverage requires a JSON boolean `complete` and `snapshot_policy` equal to
`after_each_financial_event`, `end_of_stream`, or `none`. An actual snapshot
is required to verify account state, and a partial stream cannot receive PASS.
Under `none`, PASS additionally requires a snapshot at or after the last
financial event (`FILL`, `FEE`, or `CASH_ADJUSTMENT`); with no financial
events, one snapshot suffices (ADR-002). A snapshot `fees_total_minor` that
contradicts the shadow cumulative fee total is an INV-08 failure with code
`FEE_TOTAL_MISMATCH` (ADR-001).

Every event requires integer `seq`, unique nonempty string `event_id`, and
`type`. Sequences must increase strictly in the supplied array. Gaps are allowed.

| Event type | Additional required fields |
| --- | --- |
| `ORDER_ACCEPTED` | `order_id`, `side` (`BUY` or `SELL`), `instrument`, `qty` |
| `ORDER_REJECTED` | `order_id` |
| `ORDER_CANCELLED` | `order_id` |
| `ORDER_EXPIRED` | `order_id` |
| `FILL` | `fill_id`, `order_id`, `qty`, `price` |
| `FEE` | `fee_id`, `fill_id`, `amount_minor`, `currency` |
| `CASH_ADJUSTMENT` | `adjustment_id`, `amount_minor`, `kind` (`DEPOSIT`, `WITHDRAWAL`, or `OTHER`) |
| `ACCOUNT_SNAPSHOT` | `cash_minor`, `positions`, `source_kind` (`engine_reported`, `engine_calculated`, or `exporter_normalized`) |

Identifiers are preserved exactly. Decimal strings use ASCII digits with an
optional decimal point followed by one or more digits. Position values may
start with a minus sign so negative observed values can be represented.
Order and fill quantities are positive. Prices are nonnegative. Exponential
notation, whitespace, a leading plus sign, and JSON numbers are rejected for
decimal strings. An integer field requires a JSON integer token.

Fees use positive amounts for charges and negative amounts for rebates.
Cash adjustments use their signed amount: a `DEPOSIT` amount is positive
and a `WITHDRAWAL` amount is negative, while `OTHER` accepts any integer
(including zero); a sign-contradictory `DEPOSIT` or `WITHDRAWAL` is
invalid input (ADR-004). The fee currency must match the
account settlement currency during replay. A snapshot may include an integer
`fees_total_minor`. Omission or null means the exporter did not provide a
cumulative fee observation. Snapshots record observed state. An
`engine_calculated` observation is derived within the engine.

## Mapping an exporter

1. Export one account and settlement currency per file. Capture the opening
   cash and positions immediately before the first event in the export
   window. Declare the engine's minor-unit exponent and rounding mode.
2. Preserve replay order with strictly increasing `seq` values and a unique
   `event_id` for each entry. Reuse the same `order_id` on lifecycle messages
   and their fills. Export each partial execution as its own `FILL` with its
   own `fill_id`, quantity, and execution price in the settlement currency.
3. Represent each charge or rebate as a `FEE` linked by `fill_id`. Export
   external funding and other cash adjustments as signed `CASH_ADJUSTMENT`
   events. Use minor-unit integers for both kinds of cash movement.
4. Export observed balances as `ACCOUNT_SNAPSHOT` events, with their place
   in the replay order and provenance preserved. Use `engine_reported` for
   reported observations, `engine_calculated` for engine-derived values,
   and `exporter_normalized` when the adapter normalized the observation.
   Omit fee totals the source did not provide.
5. Declare the snapshot policy actually covered by the export. For
   `after_each_financial_event`, capture a snapshot after each fill, fee, or
   cash adjustment. For `end_of_stream`, capture a terminal snapshot. Set
   `coverage.complete` to `false` when the export omits events or the
   completeness of the window is unknown.

Use [the synthetic exporter](../examples/emit_synthetic_rl_env.py) for a
complete example, and check the output with the CLI before relying on its
accounting report.

## Audit report

The root requires `schema` = `cashinvariant.report/v1`, `status`, `input_sha256`
and a nonnegative integer `event_count`. The hash is 64 lowercase hexadecimal
characters from the raw input bytes, or null when a hash is unavailable.
`PASS`, `FAIL`, `INVALID_INPUT`, and `INCOMPLETE` map to CLI exit codes 0, 1,
2, and 3 respectively.

`first_violation` and `first_state_mismatch` are optional, nullable witnesses.
Each includes `seq` and `event_id`. The violation has `invariant_id`, `code`,
and `related_event_ids`. The mismatch has `causal_event_ids` and can include
`source_kind` to describe the observation. Both witnesses can carry expected
and observed cash, positions, and fee totals. The violation can also carry
expected and observed quantities. A cash mismatch can carry `delta_minor`
(observed minus expected) and `currency`. Missing optional comparison
fields mean the comparison was unavailable or irrelevant to the witness.

`INVALID_INPUT` and `INCOMPLETE` each require a `reason` object containing
a matching `code` and a nonempty `message`.

Two optional fields qualify the evidence (ADR-003). `snapshot_evidence`
carries `source_kinds` (distinct snapshot provenance values in
first-appearance order) and `independent_external_proof`, which is true
only when an `engine_reported` snapshot sits at or after the last
financial event (the covering evidence; with no financial events any
`engine_reported` snapshot qualifies); derived evidence
(`engine_calculated`, `exporter_normalized`) is not independent external
proof. It also carries `covering_snapshot_present` (FIX-P052-08, default
`false` so earlier reports remain readable), true when a snapshot of any
`source_kind` sits after the last financial event (with no financial
events, any snapshot covers); the HTML/UI warning uses it to distinguish
derived covering evidence from no covering snapshot at all. `invariant_results` carries ten entries with `invariant_id`,
`status`, `trigger_count`, and `first_seq` (null when never triggered).

These three fields (`snapshot_evidence`, its
`covering_snapshot_present` subfield, and `invariant_results`) are
additive and optional: reports written before they existed remain
valid, and readers that ignore unknown fields need no migration.
Strict validators (`additionalProperties: false`) must validate
against the currently published
[report-v1.schema.json](../schemas/report-v1.schema.json), which
declares all three fields; a strict validator pinned to the 1.0.0
schema will reject current reports that carry them. The `schema`
string remains `cashinvariant.report/v1`.

| Invalid input code | Condition |
| --- | --- |
| `INPUT_READ_ERROR` | The local input path could not be opened or read |
| `INPUT_TOO_LARGE` | The input exceeds 10 MiB |
| `INVALID_UTF8` | The bytes are not valid UTF-8 |
| `INVALID_JSON` | The text cannot be decoded as a JSON document |
| `DUPLICATE_JSON_KEY` | A JSON object contains the same member name twice |
| `INVALID_NUMBER` | The JSON contains a fractional or exponent-form number, a non-finite constant, or an integer beyond the decoder's range |
| `SCHEMA_VALIDATION_ERROR` | The document violates the v1 field contract: wrong types, decimal-string pattern violations (including exponent form), enum violations, sign-contradictory cash adjustments, or `currency_exponent` outside 0..18 |
| `TOO_MANY_EVENTS` | More than 100,000 events are present |
| `UNKNOWN_EVENT_TYPE` | An event has an unsupported type tag |
| `DUPLICATE_EVENT_ID` | An event identifier occurs more than once |
| `NON_INCREASING_SEQ` | An event sequence is less than or equal to its predecessor |
| `DUPLICATE_ORDER_ID` | An `ORDER_ACCEPTED` reuses an order identifier that already appeared (in any prior state, including terminal) |
| `DUPLICATE_FILL_ID` | Two `FILL` events define the same fill identifier |
| `DUPLICATE_ADJUSTMENT_ID` | Two `CASH_ADJUSTMENT` events define the same adjustment identifier |
| `NUMERIC_RANGE_EXCEEDED` | A notional, cash, fee, sequence, or opening magnitude exceeds 10^30 minor units (the supported bound; exactly 10^30 is legal); applies to programmatic streams as well as loaded input, and bounds are checked before identity checks on the programmatic entry |

The two numeric-adjacent codes are distinct: `SCHEMA_VALIDATION_ERROR`
means the field contract itself does not hold (including a
`currency_exponent` outside its schema domain 0..18), while
`NUMERIC_RANGE_EXCEEDED` means schema-valid values exceed the
supported magnitude bound. Both entries assign the same code to the
same defect; on the JSON entry the loader's identity checks run
before the bounds check, so input combining an identity defect with
an out-of-bound magnitude reports the identity code there and
`NUMERIC_RANGE_EXCEEDED` programmatically (status and exit code
agree: INVALID_INPUT/2).

| Incomplete code | Condition |
| --- | --- |
| `STREAM_DECLARED_INCOMPLETE` | Coverage declares a partial stream |
| `SNAPSHOT_COVERAGE_GAP` | Required snapshot evidence is absent |

| Invariant | Violation code |
| --- | --- |
| `INV-01` | `EVENT_IDENTITY_OR_ORDER` |
| `INV-02` | `INVALID_ORDER_REFERENCE` |
| `INV-03` | `OVERFILL` |
| `INV-04` | `CASH_MISMATCH` |
| `INV-05` | `POSITION_MISMATCH` |
| `INV-06` | `CASH_LIMIT_BREACH` |
| `INV-07` | `POSITION_LIMIT_BREACH` |
| `INV-08` | `INVALID_FEE_ASSOCIATION` |
| `INV-09` | `UNBALANCED_ENTRY` |
| `INV-10` | `SNAPSHOT_COVERAGE_GAP` |

The loader enforces byte and event limits, JSON token types, member uniqueness,
and cross-event sequencing before replay. JSON Schema treats integer-valued
JSON numbers by value and cannot distinguish the tokens `1` and `1.0`.
