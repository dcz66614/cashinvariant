# REVIEW_PACK_01 — P052 CashInvariant 1.0.2 (T018 freeze source, verbatim)

Generated for the T018 re-freeze. Every file below is reproduced
verbatim from the freeze tree; the SHA-256 column is authoritative
and matches `release/RELEASE_MANIFEST.json` in source-release.zip.
Coverage rule and exclusions: see `reviews/PACK_INDEX.md`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `MANIFEST.in` | 292 | `8f0499b497f738a89bdc0ea4048b2f277068799fb78438dfd903c3121271fc4e` |
| `README.md` | 3787 | `1252253c292cbe2d61941fa354e69dfb4d61089dc25cd925231faedb6c108efd` |
| `docs/LIMITATIONS.md` | 1613 | `d46a16c573d37c8c17a7ddf30fd4fd902ac87656209264bcea36fd770eee77e4` |
| `docs/SCHEMA.md` | 10611 | `a6c4d93e2c0b92b692c093cdcc6e20cff7dc4163111e9c9d792da7bb9b3c9b15` |
| `docs/adr/ADR-001-fee-total-mismatch.md` | 1868 | `cf85f55412677ec7cd485fe4e1723a54aabf329fc9ed9d3e0d628dd0c3bd17a6` |
| `docs/adr/ADR-002-none-policy-coverage.md` | 1547 | `95fe3e7822d0d15dfb8dbde84acd62d4815acc7cc5f552aaecafa32ae5044d24` |
| `docs/adr/ADR-003-report-wire-additions.md` | 8406 | `53f0eaf017f8e2cf41f04533a44034456ccad4e81dafe0127a7472d168909f4e` |
| `docs/adr/ADR-004-programmatic-contract-parity.md` | 6468 | `b74d739a53068342043d0667262514ecbb5c6674ccb82a05e2b3c869c5f9cdb1` |
| `pyproject.toml` | 813 | `f6ec3505697a9164a91c2538a6b4329ad1f5bad542fcc1db8ac7669a53465861` |
| `schemas/events-v1.schema.json` | 12347 | `d7694b831d9905f902b69ed3fa19802500d6bc3137a7ac3b6ea3bd16309006fc` |
| `schemas/report-v1.schema.json` | 15111 | `c114d11e3a81e84efcf19024e75ff72f637559599180f0cf6df620facffb10bc` |
| `scripts/generate_fixtures.py` | 4721 | `632a52f636d15a5b34f88c63b76a73a1fe0aa6a2878147a2d22ac270aed7df1e` |
| `scripts/generate_notices.py` | 2487 | `24e549513c28da6478330d0a4cd8c5feee63ae1861f47fdf042de6e7492329cc` |

## `MANIFEST.in`

````
include .streamlit/config.toml requirements.lock
include release/README.md
recursive-include docs *.md
recursive-include examples *.py *.json
recursive-include schemas *.json
recursive-include scripts *.py
recursive-include tests *.py *.md
recursive-include src/cashinvariant/fixtures *.json
````

## `README.md`

````
# CashInvariant 1.0.2

CashInvariant is a local accounting validator for synthetic trading simulation
accounts. It replays orders, fills, fees, and cash adjustments in an independent
ledger, then compares the reconstructed cash and positions with the engine's
account snapshots. The report identifies the first invariant violation and
the first observed state mismatch when those witnesses are available.

## Install

Use Python 3.12 or newer. Run these commands from the repository root or the
unpacked source distribution.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

On Windows PowerShell, use `py -3.12 -m venv .venv` and
`.\.venv\Scripts\Activate.ps1`. See the
[platform validation status](docs/LIMITATIONS.md#validation-scope).

## CLI quickstart

Run the valid buy fixture, CI-A. It prints `PASS (3 events)` and exits with
code `0`.

```sh
python -m cashinvariant audit examples/fixtures/CI-A-valid-buy.json --report out/CI-A.json
```

Run the dropped cash update fixture, CI-G. It prints `FAIL (5 events)` and
exits with code `1`.

```sh
python -m cashinvariant audit examples/fixtures/CI-G-cash-update-dropped.json \
  --report out/CI-G.json --html out/CI-G.html
```

The CI-G JSON report gives `CASH_LIMIT_BREACH` at event sequence 4 and the
cash snapshot mismatch at sequence 5. Open `out/CI-G.html` in a browser for the
timeline and witness details. The HTML report is self-contained.

| Exit code | Status | Meaning |
| ---: | --- | --- |
| 0 | `PASS` | Required snapshot coverage is present and all checks pass. |
| 1 | `FAIL` | An invariant violation is proven. |
| 2 | `INVALID_INPUT` | The input could not be read or fails validation. |
| 3 | `INCOMPLETE` | The event stream or snapshot coverage is insufficient to verify a pass. |

The installed `cashinvariant` command is equivalent to
`python -m cashinvariant`.

## Local UI

Run the Streamlit app from the source directory that contains `pyproject.toml`.

```sh
python -m streamlit run src/cashinvariant/ui/app.py
```

Open the loopback address printed by Streamlit, usually
`http://127.0.0.1:8501`. Select a synthetic fixture or upload a synthetic event
stream, then choose **Run audit**. Inspect the first violation, the cash and
position timelines, and individual events. Download the JSON or standalone
HTML report from the results. Auditing runs locally without a model service.

## Input and report schema

An input uses `cashinvariant.events/v1` and provides an account header, a
coverage declaration, and a strictly ordered event array. Use integers for
money in settlement minor units, decimal strings for quantities and prices,
and stable IDs for order and fill references. The audit writes a
`cashinvariant.report/v1` JSON report with a status, input digest, invariant
results, witnesses when available, and an event trace.

See the [wire contracts and exporter mapping](docs/SCHEMA.md) and the
[v1.0.2 limitations](docs/LIMITATIONS.md).

## Development

From the Git checkout, install the locked dependencies and the editable
project, then run the tests.

```sh
python -m pip install -r requirements.lock
python -m pip install -e . --no-deps
python -m pytest -q
python scripts/verify_s0.py --seed 20261129
python -m build
```

The verifier writes its evidence to `evidence/`. The build writes the wheel
and source distribution to `dist/`. See [local release builds](release/README.md).

The full test suite runs under both supported install modes — editable
(`pip install -e .`) and non-editable (`pip install .` or an installed
wheel) — because the 14 golden fixtures ship as package data
(`cashinvariant/fixtures`) as well as in `examples/fixtures`.

## License

[MIT](LICENSE). Direct dependencies are listed in the
[third-party notices](THIRD_PARTY_NOTICES.md).
````

## `docs/LIMITATIONS.md`

````
# CashInvariant v1.0 limitations

## Account and replay model

- Each audit covers a single cash account in `CASH_LONG_ONLY` mode and one
  settlement currency. Multiple instruments are supported when their prices
  use the settlement currency.
- Settlement cash and instrument positions must remain nonnegative. The
  scope excludes margin, borrowing, leverage, short selling, FX conversion,
  and derivatives.
- CashInvariant checks settlement cash. Pending-order reservations and the
  split between `locked` and `free` cash are outside this model.
- The tool covers replay and conservation checks. Matching, trade execution,
  source-engine repair, cost basis, P&L, tax, and financial statements are
  outside its scope.

## Evidence and input limits

- The opening balances, historical events, and snapshots come from the
  supplied export. A consistent but incorrect export can pass. In particular,
  an `engine_calculated` snapshot comes from the same engine and provides no
  independent corroboration. Preserve the observation source and indicate
  incomplete coverage in the export.
- A sparse snapshot policy can locate a mismatch within an interval. The
  report can identify related events in that interval without proving a
  unique root cause.
- Inputs are local UTF-8 JSON, limited to 10 MiB and 100,000 events. The
  source distribution includes synthetic fixtures and a sample exporter.
  Engine-specific adapters are outside v1.0.

## Validation scope

Acceptance used synthetic data on Linux with Python 3.12.3. Windows and
macOS are `NOT_TESTED`. Real-user validation has not been performed.
````

## `docs/SCHEMA.md`

````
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
````

## `docs/adr/ADR-001-fee-total-mismatch.md`

````
# ADR-001: Snapshot fee-total mismatch is an INV-08 failure

Status: accepted (FIX-P052-03, T014 review finding P1-3)

## Context

PROJECT_BOOK FR-09 requires the validator to compare supplied snapshot
observations against the shadow ledger, and FR-11 requires the earliest
failure to be reported. INV-08 governs fee association and fee accounting.
The Book's ten invariants do not explicitly assign a code to a snapshot
whose optional `fees_total_minor` contradicts the shadow cumulative fee
total. Before this change the difference was recorded in
`first_state_mismatch` but the report status stayed PASS, so automation
trusting PASS missed a supplied fee discrepancy (reviewer probe `fees`:
expected 0, observed 1, exit 0).

## Decision

A snapshot `fees_total_minor` that differs from the shadow cumulative fee
total at that point is an INV-08 violation with code `FEE_TOTAL_MISMATCH`.
The violation carries `expected_fees_total_minor`,
`observed_fees_total_minor`, the settlement currency, and the financial
event IDs since the last fully matching snapshot plus the snapshot event
ID. The report status is FAIL (CLI exit 1). The difference continues to be
recorded in `first_state_mismatch` with its causal event IDs.

This mapping does not assume a fee event is missing: the mismatch may come
from a dropped, duplicated, or mispriced fee, or from an exporter error.
INV-08 is the fee-accounting invariant, so the fee-total observation is
checked there rather than under INV-04 (cash), because cash can reconcile
while the fee total does not.

## Consequences

- `FEE_TOTAL_MISMATCH` joins the report `ViolationCode` enum (additive).
- A matching or omitted `fees_total_minor` behaves exactly as before.
- Streams that previously passed with a contradictory fee total now fail;
  the 14 golden fixtures are unaffected (none supplies a contradictory
  fee total).
````

## `docs/adr/ADR-002-none-policy-coverage.md`

````
# ADR-002: Minimum snapshot evidence for snapshot_policy "none"

Status: accepted (FIX-P052-03, T014 review finding P1-4)

## Context

PROJECT_BOOK FR-10 and INV-10 require snapshot evidence sufficient to
verify account state, and §7.7 maps insufficient evidence to INCOMPLETE.
The Book does not define the `none` snapshot policy in detail. Before this
change, any single snapshot satisfied policy `none`, so an opening
snapshot alone could certify a later trade (reviewer probe `none`:
PASS/0 with no balance observation after the buy). An opening observation
cannot distinguish a successful debit from a dropped one.

## Decision

Under snapshot_policy `none`, PASS requires at least one
`ACCOUNT_SNAPSHOT` at or after the last financial event (`FILL`, `FEE`,
or `CASH_ADJUSTMENT`) in stream order. If the stream has no financial
events, any one snapshot (for example an opening snapshot) suffices. A
stream with no snapshot at all remains a coverage gap, as before.

When the requirement is unmet, INV-10 is INCOMPLETE with reason
`SNAPSHOT_COVERAGE_GAP` (CLI exit 3), and the first uncovered sequence is
the last financial event's seq. The `after_each_financial_event` and
`end_of_stream` policies are unchanged.

## Consequences

- Policy `none` still imposes no intermediate-snapshot requirement; it
  only requires terminal evidence covering the financial activity.
- Exporters using `none` must include a closing snapshot whenever the
  window contains financial events.
- The 14 golden fixtures are unaffected (none uses policy `none`).
````

## `docs/adr/ADR-003-report-wire-additions.md`

````
# ADR-003: Report wire additions — snapshot evidence and invariant summaries

Status: accepted (FIX-P052-05, T014 review findings P2-1, P2-2, P2-3)

## Context

PROJECT_BOOK §7.2 requires snapshot provenance to remain visible, and
§9.2/§13 require invariant detail beyond the first witnesses. Before this
change the JSON report dropped both: derived (`engine_calculated`)
evidence was indistinguishable from independent proof in JSON and HTML
(review probe `derived`), and invariant trigger detail existed only in
the in-process report and HTML matrix. The frozen report schema could
not accept either field, so this ADR records the wire extension per
Plan §11 instead of silently changing v1.

## Decision

Two optional, backward-compatible fields join `cashinvariant.report/v1`:

- `snapshot_evidence`: `{source_kinds, independent_external_proof}`.
  `source_kinds` lists the distinct snapshot `source_kind` values in
  first-appearance order. `independent_external_proof` is true only when
  at least one `engine_reported` snapshot is present; `engine_calculated`
  and `exporter_normalized` snapshots are derived values and do not
  constitute independent external proof. When snapshots exist but none is
  `engine_reported`, the HTML export and the Streamlit UI show a visible
  warning naming the derived kinds.
- `invariant_results`: ten entries `{invariant_id, status,
  trigger_count, first_seq}`, one per invariant INV-01..INV-10 in order.
  `trigger_count` counts the evaluations at which the invariant's
  failure condition held (for INV-10, 1 when coverage is incomplete);
  `first_seq` is the sequence of the first trigger, or null. The HTML
  and UI invariant matrices show the same trigger counts.

Both fields are optional in the schema: reports written before this ADR
remain valid, and consumers may ignore the new fields. The event timeline
in HTML and the UI additionally shows fill economics (quantity, price,
notional), position changes, and fee linkage (`fee_id → fill_id`) from
the existing trace; these are presentation-only and do not change the
wire format. The UI fixture selector gains a clearly labeled synthetic
rebate demo (negative fee) built in code and validated through
`validate_stream`; the 14 golden fixtures are unchanged.

## Consequences

- `schemas/report-v1.schema.json` is regenerated from the Pydantic models
  with the two optional fields; no existing field changes meaning.
- Report consumers can now distinguish independent proof from derived
  evidence and can see every invariant's outcome without the UI.
- Statuses, exit codes, and the 14 golden outcomes are unchanged.

## Addendum (FIX-P052-06, T014 round-2 findings P2-1, P3-1, P3-2)

### Covering-snapshot definition of `independent_external_proof` (P3-1)

The original definition (true when *any* snapshot is `engine_reported`)
let an `engine_reported` opening snapshot certify trades whose covering
evidence was derived. The field now means: true only when at least one
`engine_reported` snapshot sits at or after the last financial event
(FILL/FEE/CASH_ADJUSTMENT) — the snapshot(s) relied on for coverage. With
no financial events, any `engine_reported` snapshot qualifies. A stream
whose covering snapshot is `engine_calculated` or `exporter_normalized`
reports `independent_external_proof: false` and shows the derived-evidence
warning in HTML/UI even if an earlier snapshot was `engine_reported`.
`source_kinds` is unchanged (distinct kinds in first-appearance order).
This narrows a presentation flag only; statuses, exit codes, and golden
outcomes are unchanged, and no wire field changes shape.

### Programmatic totality and check precedence (P2-1)

`validate_stream` is now total for any constructible `EventStream`:
the canonical digest is computed over a bounded projection (ints beyond
the stringification-safe range are replaced by a deterministic
sign/bits/SHA-256 marker; bounded streams digest exactly as before), and
structural (`SCHEMA_VALIDATION_ERROR`) and numeric
(`NUMERIC_RANGE_EXCEEDED`) bounds checks run before identity checks and
replay. Oversized programmatic integers (4,300+ digits) therefore return
a structured INVALID_INPUT report whose JSON serialization succeeds,
instead of raising `ValueError`. Reason messages never interpolate raw
sequence values (clipped via `seq_label`) or unbounded identifiers.
Precedence consequence: a stream combining an identity defect with an
out-of-bound magnitude now reports `NUMERIC_RANGE_EXCEEDED` where it
previously reported the identity code (or raised, at 4,300+ digits);
status and exit code are INVALID_INPUT/2 either way. Loader/CLI behavior
is unchanged (the loader still rejects such input first).

### Loader/programmatic summary difference accepted (P3-2)

Disposition: accepted as documented behavior, no code change. The same
identity defect yields `event_count: 0` with all invariants
NOT_EVALUATED via the CLI loader, and an INV-01 FAIL summary with a
`first_violation` via `validate_stream`. Status (INVALID_INPUT), exit
code (2), and reason code agree on both paths. The loader rejects the
input before a stream exists, so synthesizing an INV-01 witness there
would require fabricating a seq/event_id the loader cannot attest;
consumers should key on status + reason code, which are path-stable.

## Addendum (FIX-P052-08, 2026-12-20): `covering_snapshot_present`

Final review R1 found the evidence warning misleading for a stream
whose only snapshot is an opening snapshot: with `engine_reported` in
`source_kinds` but `independent_external_proof: false` (the opening
snapshot predates later financial activity), the warning called that
snapshot "evidence covering the latest financial activity", describing
absent coverage as derived coverage. Both the HTML export and the UI
render the warning from the report alone, so the distinction has to
live in the report data.

`SnapshotEvidence` gains the additive optional field
`covering_snapshot_present: bool` with default `false`; reports
written before this addendum remain readable and validate unchanged.
`_snapshot_evidence` sets it true when an `AccountSnapshot` of any
`source_kind` sits after the last financial event
(FILL/FEE/CASH_ADJUSTMENT); with no financial events any snapshot
covers, the same basis as the covering-snapshot definition of
`independent_external_proof` above. `independent_external_proof` and
`source_kinds` are unchanged.

`evidence_warning` now has three states: independent proof → no
warning; covering snapshot present but not independent proof →
"Snapshot evidence covering the latest financial activity ({kinds})
is derived and does not constitute independent external proof."; no
covering snapshot → "No snapshot covers the latest financial
activity. Snapshot evidence ({kinds}) does not constitute independent
external proof." Empty `source_kinds` still yields no warning.
`schemas/report-v1.schema.json` is regenerated from the models (the
diff is the one new property). Statuses, exit codes, and the 14
golden outcomes are unchanged.

## Addendum (FIX-P052-09, 2026-12-20): spec registration and strict-validator upgrade (R2)

Final review R2 held R1-04 open on two registration gaps. First,
`covering_snapshot_present` — the third additive report field — was
recorded here and in `docs/SCHEMA.md` but not in the frozen-spec
amendment: validating a current CI-A report against the 1.0.0 report
schema fails at `snapshot_evidence` because the strict schema
(`additionalProperties: false`) does not declare the field. Second,
Amendment 1.0.1 item 3 stated that old readers could ignore the new
fields without migration, which is false for strict validators.

Contract Amendment 1.0.2 item 3′ now registers all three additive
fields explicitly and states the compatibility rule precisely:
reports written before the additions remain valid under the current
schema; lenient readers (ignore unknown fields) need no migration;
strict validators pinned to the 1.0.0 schema must upgrade to the
currently published `schemas/report-v1.schema.json`, which declares
all three fields. The report `schema` string remains
`cashinvariant.report/v1` (additive change, no version bump), so
strict consumers must track the published schema file rather than a
frozen 1.0.0 copy. No wire field changes shape in this addendum; the
totality hardening for `model_construct` streams is recorded in
ADR-004's R2 addendum.
````

## `docs/adr/ADR-004-programmatic-contract-parity.md`

````
# ADR-004: Programmatic contract parity and cash-adjustment sign rule

Status: accepted (FIX-P052-07, final-review R1 findings R1-02, R1-03)

## Context

Final review R1 reproduced two P1 defects against the frozen 1.0.0
build:

- R1-02: the programmatic API accepted field values the JSON contract
  rejects. `structural_reason` checked only that quantities and prices
  parsed as finite decimals and never checked `account.mode`, so a
  stream with a fill price of `-1` or `1E2`, a zero fill quantity, or
  `mode: "MARGIN"` injected via `model_copy` returned PASS, while the
  equivalent JSON input was rejected as INVALID_INPUT.
- R1-03: sign-contradictory cash adjustments were applied as reverse
  adjustments. PROJECT_BOOK §7.4 defines deposits as positive and
  withdrawals as negative, but neither the schema model nor the JSON
  Schema enforced the pairing, so `DEPOSIT -100` and `WITHDRAWAL +100`
  both returned PASS through the CLI.

The v1 field contract itself is not in dispute: the JSON entry already
enforced the quantity, price, mode, and exponent constraints. The
defects are enforcement gaps — one entry stricter than the other, and
one documented sign convention enforced nowhere.

## Decision

Both entries now enforce the same field contract, and the sign
convention is part of that contract:

- `CashAdjustment` carries a model validator: `DEPOSIT` requires
  `amount_minor > 0`, `WITHDRAWAL` requires `amount_minor < 0`, and
  `OTHER` is unrestricted. The same constraint is expressed in the
  published JSON Schema via `json_schema_extra` `allOf`/`if`-`then`
  clauses (`exclusiveMinimum`/`exclusiveMaximum`), following the
  `AuditReport` precedent, and `schemas/events-v1.schema.json` is
  regenerated from the models. Violations take the existing
  SCHEMA_VALIDATION_ERROR / INVALID_INPUT path on every entry.
- `structural_reason` mirrors the full field contract by hand: the
  `schema` literal, `account.mode`, the `currency_exponent` range
  0..18, `QuantityString` for order and fill quantities,
  `PriceString` for fill prices, the adjustment `kind` enumeration,
  and the kind/sign rule, alongside the constraints it already
  mirrored (identifiers, currency pattern, rounding and policy
  literals, position decimal strings, snapshot source kinds, integer
  types). The per-event `type` literal remains enforced by
  `identity_error` as UNKNOWN_EVENT_TYPE, matching the loader, rather
  than being duplicated in the structural pass.
- The mirror stays manual instead of re-validating the whole stream
  through Pydantic inside `validate_stream`: the structural pass runs
  on every call, including the 100,000-event performance gate, and a
  full model re-validation would put that gate at risk for no
  semantic gain. Equivalence with the JSON contract is instead pinned
  by dual-entry regression tests (`tests/test_r1_fixes.py`): each
  illegal variant must be rejected by the loader and, injected via
  `model_copy`, by `validate_stream`, with the same reason code.

### Zero-amount DEPOSIT and WITHDRAWAL are rejected

A zero deposit moves no cash and a zero withdrawal moves no cash, so
either could be treated as a harmless no-op. They are rejected
because the kind is a directional claim: `DEPOSIT 0` asserts an
inflow that did not happen, and accepting it would leave the sign
rule with a silent exception exactly where exporter bugs (a dropped
sign, a zeroed amount) are most likely to hide. Exporters with a
genuine zero-valued adjustment have `OTHER`, whose convention is
unchanged: any integer, including zero and negative amounts, applied
as its signed value. `Fee.amount_minor` likewise keeps its documented
convention (negative is a rebate, §7.4) and gains no restriction.

### Exponent precedence consequence

An out-of-range `currency_exponent` injected programmatically now
reports SCHEMA_VALIDATION_ERROR from the structural pass, matching
the JSON loader, where FIX-P052-06 reported NUMERIC_RANGE_EXCEEDED
from the later bounds pass. Status and exit code are INVALID_INPUT/2
either way; the bounds pass keeps its exponent check as defense in
depth. The affected regression test was updated to assert the
loader-equivalent code.

## Consequences

- The v1 contract's meaning is unchanged for every stream that was
  previously accepted as valid: formulas, rounding, invariants,
  statuses, exit codes, and the 14 golden outcomes are untouched, and
  `schemas/events-v1.schema.json` differs only by the added
  `CashAdjustment` `allOf` clauses.
- Streams that previously slipped through one entry — non-contract
  quantities, prices, modes, exponents, schema versions, and
  sign-contradictory or zero directional adjustments — are now
  INVALID_INPUT on both entries.
- A future field-contract change must update three places together:
  the Pydantic model, the `structural_reason` mirror, and the
  dual-entry test battery; the published-schema consistency test
  catches a stale schema file.

## Addendum (FIX-P052-09, 2026-12-20): totality for `model_construct` streams (R2-01)

Final review R2 found the totality promise incomplete: the manual
mirror read attributes directly, so a stream assembled with
`model_construct` and missing fields — no `events`, an event without
`kind`, a header without `currency_exponent` — raised
`AttributeError` out of `validate_stream` instead of returning a
report, and a malformed `input_sha256` argument made report
construction raise `ValidationError`. The mirror is now total by
construction: every attribute is read through `getattr` with a
default, so a missing or mistyped field is a structural rejection
(`SCHEMA_VALIDATION_ERROR`), never an exception. `validate_stream`
additionally sanitizes the digest argument (a malformed digest is
treated as absent and the canonical digest is computed) and wraps
the audit in a safety net that converts any residual unexpected
failure into a structured INVALID_INPUT report built only from
literal-safe fields. Date-like strings in typed fields are rejected
by the same mirror (a `seq`, `qty`, `side`, position value, or
`currency` of `"2026-13-45"` fails its field contract); a mismatched
event `type` literal keeps loader parity as `UNKNOWN_EVENT_TYPE`
(INV-01). Regression coverage: `tests/test_r2_fixes.py` (missing
fields, date-string matrix with and without a snapshot, malformed
digest, non-stream inputs), each asserting a returned, serializable
report. No verdict for any previously valid stream changes.
````

## `pyproject.toml`

````
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "cashinvariant"
version = "1.0.2"
description = "Independent cash-position conservation validator for trading simulation accounts"
readme = "README.md"
requires-python = ">=3.12"
license = "MIT"
license-files = ["LICENSE", "THIRD_PARTY_NOTICES.md"]
authors = [{ name = "CashInvariant contributors" }]
dependencies = [
    "pydantic>=2,<3",
    "streamlit>=1,<2",
    "plotly>=6,<7",
]

[project.optional-dependencies]
dev = [
    "pytest",
    "hypothesis>=6,<7",
    "build",
]

[project.scripts]
cashinvariant = "cashinvariant.__main__:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
cashinvariant = ["fixtures/*.json"]

[tool.pytest.ini_options]
testpaths = ["tests"]
````

## `schemas/events-v1.schema.json`

````
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$defs": {
    "AccountHeader": {
      "additionalProperties": false,
      "properties": {
        "account_id": {
          "minLength": 1,
          "title": "Account Id",
          "type": "string"
        },
        "mode": {
          "const": "CASH_LONG_ONLY",
          "title": "Mode",
          "type": "string"
        },
        "currency": {
          "pattern": "^[A-Z]{3}$(?![\\s\\S])",
          "title": "Currency",
          "type": "string"
        },
        "currency_exponent": {
          "maximum": 18,
          "minimum": 0,
          "title": "Currency Exponent",
          "type": "integer"
        },
        "rounding": {
          "enum": [
            "ROUND_HALF_EVEN",
            "ROUND_HALF_UP"
          ],
          "title": "Rounding",
          "type": "string"
        },
        "opening_cash_minor": {
          "title": "Opening Cash Minor",
          "type": "integer"
        },
        "opening_positions": {
          "additionalProperties": {
            "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
            "type": "string"
          },
          "propertyNames": {
            "minLength": 1
          },
          "title": "Opening Positions",
          "type": "object"
        }
      },
      "required": [
        "account_id",
        "mode",
        "currency",
        "currency_exponent",
        "rounding",
        "opening_cash_minor",
        "opening_positions"
      ],
      "title": "AccountHeader",
      "type": "object"
    },
    "AccountSnapshot": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "type": {
          "const": "ACCOUNT_SNAPSHOT",
          "title": "Type",
          "type": "string"
        },
        "cash_minor": {
          "title": "Cash Minor",
          "type": "integer"
        },
        "positions": {
          "additionalProperties": {
            "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
            "type": "string"
          },
          "propertyNames": {
            "minLength": 1
          },
          "title": "Positions",
          "type": "object"
        },
        "source_kind": {
          "enum": [
            "engine_reported",
            "engine_calculated",
            "exporter_normalized"
          ],
          "title": "Source Kind",
          "type": "string"
        },
        "fees_total_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Fees Total Minor"
        }
      },
      "required": [
        "seq",
        "event_id",
        "type",
        "cash_minor",
        "positions",
        "source_kind"
      ],
      "title": "AccountSnapshot",
      "type": "object"
    },
    "CashAdjustment": {
      "additionalProperties": false,
      "allOf": [
        {
          "if": {
            "properties": {
              "kind": {
                "const": "DEPOSIT"
              }
            }
          },
          "then": {
            "properties": {
              "amount_minor": {
                "exclusiveMinimum": 0
              }
            }
          }
        },
        {
          "if": {
            "properties": {
              "kind": {
                "const": "WITHDRAWAL"
              }
            }
          },
          "then": {
            "properties": {
              "amount_minor": {
                "exclusiveMaximum": 0
              }
            }
          }
        }
      ],
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "type": {
          "const": "CASH_ADJUSTMENT",
          "title": "Type",
          "type": "string"
        },
        "adjustment_id": {
          "minLength": 1,
          "title": "Adjustment Id",
          "type": "string"
        },
        "amount_minor": {
          "title": "Amount Minor",
          "type": "integer"
        },
        "kind": {
          "enum": [
            "DEPOSIT",
            "WITHDRAWAL",
            "OTHER"
          ],
          "title": "Kind",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "type",
        "adjustment_id",
        "amount_minor",
        "kind"
      ],
      "title": "CashAdjustment",
      "type": "object"
    },
    "Coverage": {
      "additionalProperties": false,
      "properties": {
        "complete": {
          "title": "Complete",
          "type": "boolean"
        },
        "snapshot_policy": {
          "enum": [
            "after_each_financial_event",
            "end_of_stream",
            "none"
          ],
          "title": "Snapshot Policy",
          "type": "string"
        }
      },
      "required": [
        "complete",
        "snapshot_policy"
      ],
      "title": "Coverage",
      "type": "object"
    },
    "Fee": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "type": {
          "const": "FEE",
          "title": "Type",
          "type": "string"
        },
        "fee_id": {
          "minLength": 1,
          "title": "Fee Id",
          "type": "string"
        },
        "fill_id": {
          "minLength": 1,
          "title": "Fill Id",
          "type": "string"
        },
        "amount_minor": {
          "title": "Amount Minor",
          "type": "integer"
        },
        "currency": {
          "pattern": "^[A-Z]{3}$(?![\\s\\S])",
          "title": "Currency",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "type",
        "fee_id",
        "fill_id",
        "amount_minor",
        "currency"
      ],
      "title": "Fee",
      "type": "object"
    },
    "Fill": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "order_id": {
          "minLength": 1,
          "title": "Order Id",
          "type": "string"
        },
        "type": {
          "const": "FILL",
          "title": "Type",
          "type": "string"
        },
        "fill_id": {
          "minLength": 1,
          "title": "Fill Id",
          "type": "string"
        },
        "qty": {
          "pattern": "^(?=[0-9.]*[1-9])[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
          "title": "Qty",
          "type": "string"
        },
        "price": {
          "pattern": "^[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
          "title": "Price",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "order_id",
        "type",
        "fill_id",
        "qty",
        "price"
      ],
      "title": "Fill",
      "type": "object"
    },
    "OrderAccepted": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "order_id": {
          "minLength": 1,
          "title": "Order Id",
          "type": "string"
        },
        "type": {
          "const": "ORDER_ACCEPTED",
          "title": "Type",
          "type": "string"
        },
        "side": {
          "enum": [
            "BUY",
            "SELL"
          ],
          "title": "Side",
          "type": "string"
        },
        "instrument": {
          "minLength": 1,
          "title": "Instrument",
          "type": "string"
        },
        "qty": {
          "pattern": "^(?=[0-9.]*[1-9])[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
          "title": "Qty",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "order_id",
        "type",
        "side",
        "instrument",
        "qty"
      ],
      "title": "OrderAccepted",
      "type": "object"
    },
    "OrderCancelled": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "order_id": {
          "minLength": 1,
          "title": "Order Id",
          "type": "string"
        },
        "type": {
          "const": "ORDER_CANCELLED",
          "title": "Type",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "order_id",
        "type"
      ],
      "title": "OrderCancelled",
      "type": "object"
    },
    "OrderExpired": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "order_id": {
          "minLength": 1,
          "title": "Order Id",
          "type": "string"
        },
        "type": {
          "const": "ORDER_EXPIRED",
          "title": "Type",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "order_id",
        "type"
      ],
      "title": "OrderExpired",
      "type": "object"
    },
    "OrderRejected": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "order_id": {
          "minLength": 1,
          "title": "Order Id",
          "type": "string"
        },
        "type": {
          "const": "ORDER_REJECTED",
          "title": "Type",
          "type": "string"
        }
      },
      "required": [
        "seq",
        "event_id",
        "order_id",
        "type"
      ],
      "title": "OrderRejected",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "properties": {
    "schema": {
      "const": "cashinvariant.events/v1",
      "title": "Schema",
      "type": "string"
    },
    "account": {
      "$ref": "#/$defs/AccountHeader"
    },
    "coverage": {
      "$ref": "#/$defs/Coverage"
    },
    "events": {
      "items": {
        "discriminator": {
          "mapping": {
            "ACCOUNT_SNAPSHOT": "#/$defs/AccountSnapshot",
            "CASH_ADJUSTMENT": "#/$defs/CashAdjustment",
            "FEE": "#/$defs/Fee",
            "FILL": "#/$defs/Fill",
            "ORDER_ACCEPTED": "#/$defs/OrderAccepted",
            "ORDER_CANCELLED": "#/$defs/OrderCancelled",
            "ORDER_EXPIRED": "#/$defs/OrderExpired",
            "ORDER_REJECTED": "#/$defs/OrderRejected"
          },
          "propertyName": "type"
        },
        "oneOf": [
          {
            "$ref": "#/$defs/OrderAccepted"
          },
          {
            "$ref": "#/$defs/OrderRejected"
          },
          {
            "$ref": "#/$defs/OrderCancelled"
          },
          {
            "$ref": "#/$defs/OrderExpired"
          },
          {
            "$ref": "#/$defs/Fill"
          },
          {
            "$ref": "#/$defs/Fee"
          },
          {
            "$ref": "#/$defs/CashAdjustment"
          },
          {
            "$ref": "#/$defs/AccountSnapshot"
          }
        ]
      },
      "title": "Events",
      "type": "array"
    }
  },
  "required": [
    "schema",
    "account",
    "coverage",
    "events"
  ],
  "title": "EventStream",
  "type": "object"
}
````

## `schemas/report-v1.schema.json`

````
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$defs": {
    "InvariantSummary": {
      "additionalProperties": false,
      "description": "Wire summary of one invariant evaluation (ADR-003).",
      "properties": {
        "invariant_id": {
          "enum": [
            "INV-01",
            "INV-02",
            "INV-03",
            "INV-04",
            "INV-05",
            "INV-06",
            "INV-07",
            "INV-08",
            "INV-09",
            "INV-10"
          ],
          "title": "Invariant Id",
          "type": "string"
        },
        "status": {
          "enum": [
            "PASS",
            "FAIL",
            "INCOMPLETE",
            "NOT_EVALUATED"
          ],
          "title": "Status",
          "type": "string"
        },
        "trigger_count": {
          "minimum": 0,
          "title": "Trigger Count",
          "type": "integer"
        },
        "first_seq": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "title": "First Seq"
        }
      },
      "required": [
        "invariant_id",
        "status",
        "trigger_count",
        "first_seq"
      ],
      "title": "InvariantSummary",
      "type": "object"
    },
    "ReportReason": {
      "additionalProperties": false,
      "properties": {
        "code": {
          "anyOf": [
            {
              "enum": [
                "INPUT_READ_ERROR",
                "INPUT_TOO_LARGE",
                "INVALID_UTF8",
                "INVALID_JSON",
                "DUPLICATE_JSON_KEY",
                "INVALID_NUMBER",
                "SCHEMA_VALIDATION_ERROR",
                "TOO_MANY_EVENTS",
                "UNKNOWN_EVENT_TYPE",
                "DUPLICATE_EVENT_ID",
                "NON_INCREASING_SEQ",
                "DUPLICATE_ORDER_ID",
                "DUPLICATE_FILL_ID",
                "DUPLICATE_ADJUSTMENT_ID",
                "NUMERIC_RANGE_EXCEEDED"
              ],
              "type": "string"
            },
            {
              "enum": [
                "STREAM_DECLARED_INCOMPLETE",
                "SNAPSHOT_COVERAGE_GAP"
              ],
              "type": "string"
            }
          ],
          "title": "Code"
        },
        "message": {
          "minLength": 1,
          "title": "Message",
          "type": "string"
        }
      },
      "required": [
        "code",
        "message"
      ],
      "title": "ReportReason",
      "type": "object"
    },
    "SnapshotEvidence": {
      "additionalProperties": false,
      "description": "Provenance qualification for the snapshots in a report (ADR-003).",
      "properties": {
        "source_kinds": {
          "items": {
            "enum": [
              "engine_reported",
              "engine_calculated",
              "exporter_normalized"
            ],
            "type": "string"
          },
          "title": "Source Kinds",
          "type": "array"
        },
        "independent_external_proof": {
          "title": "Independent External Proof",
          "type": "boolean"
        },
        "covering_snapshot_present": {
          "default": false,
          "title": "Covering Snapshot Present",
          "type": "boolean"
        }
      },
      "required": [
        "source_kinds",
        "independent_external_proof"
      ],
      "title": "SnapshotEvidence",
      "type": "object"
    },
    "StateMismatch": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "causal_event_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "title": "Causal Event Ids",
          "type": "array"
        },
        "expected_cash_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Cash Minor"
        },
        "observed_cash_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Cash Minor"
        },
        "delta_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Delta Minor"
        },
        "currency": {
          "anyOf": [
            {
              "pattern": "^[A-Z]{3}$(?![\\s\\S])",
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Currency"
        },
        "expected_positions": {
          "anyOf": [
            {
              "additionalProperties": {
                "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
                "type": "string"
              },
              "propertyNames": {
                "minLength": 1
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Positions"
        },
        "observed_positions": {
          "anyOf": [
            {
              "additionalProperties": {
                "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
                "type": "string"
              },
              "propertyNames": {
                "minLength": 1
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Positions"
        },
        "expected_fees_total_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Fees Total Minor"
        },
        "observed_fees_total_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Fees Total Minor"
        },
        "source_kind": {
          "anyOf": [
            {
              "enum": [
                "engine_reported",
                "engine_calculated",
                "exporter_normalized"
              ],
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Source Kind"
        }
      },
      "required": [
        "seq",
        "event_id",
        "causal_event_ids"
      ],
      "title": "StateMismatch",
      "type": "object"
    },
    "Violation": {
      "additionalProperties": false,
      "properties": {
        "seq": {
          "title": "Seq",
          "type": "integer"
        },
        "event_id": {
          "minLength": 1,
          "title": "Event Id",
          "type": "string"
        },
        "invariant_id": {
          "enum": [
            "INV-01",
            "INV-02",
            "INV-03",
            "INV-04",
            "INV-05",
            "INV-06",
            "INV-07",
            "INV-08",
            "INV-09",
            "INV-10"
          ],
          "title": "Invariant Id",
          "type": "string"
        },
        "code": {
          "enum": [
            "EVENT_IDENTITY_OR_ORDER",
            "INVALID_ORDER_REFERENCE",
            "OVERFILL",
            "CASH_MISMATCH",
            "POSITION_MISMATCH",
            "CASH_LIMIT_BREACH",
            "POSITION_LIMIT_BREACH",
            "INVALID_FEE_ASSOCIATION",
            "UNBALANCED_ENTRY",
            "SNAPSHOT_COVERAGE_GAP",
            "FEE_TOTAL_MISMATCH"
          ],
          "title": "Code",
          "type": "string"
        },
        "related_event_ids": {
          "items": {
            "minLength": 1,
            "type": "string"
          },
          "title": "Related Event Ids",
          "type": "array"
        },
        "expected_cash_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Cash Minor"
        },
        "observed_cash_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Cash Minor"
        },
        "expected_positions": {
          "anyOf": [
            {
              "additionalProperties": {
                "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
                "type": "string"
              },
              "propertyNames": {
                "minLength": 1
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Positions"
        },
        "observed_positions": {
          "anyOf": [
            {
              "additionalProperties": {
                "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
                "type": "string"
              },
              "propertyNames": {
                "minLength": 1
              },
              "type": "object"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Positions"
        },
        "expected_fees_total_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Fees Total Minor"
        },
        "observed_fees_total_minor": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Fees Total Minor"
        },
        "expected_qty": {
          "anyOf": [
            {
              "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Expected Qty"
        },
        "observed_qty": {
          "anyOf": [
            {
              "pattern": "^-?[0-9]+(?:\\.[0-9]+)?$(?![\\s\\S])",
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Observed Qty"
        },
        "currency": {
          "anyOf": [
            {
              "pattern": "^[A-Z]{3}$(?![\\s\\S])",
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "title": "Currency"
        }
      },
      "required": [
        "seq",
        "event_id",
        "invariant_id",
        "code",
        "related_event_ids"
      ],
      "title": "Violation",
      "type": "object"
    }
  },
  "additionalProperties": false,
  "allOf": [
    {
      "if": {
        "properties": {
          "status": {
            "const": "INVALID_INPUT"
          }
        }
      },
      "then": {
        "properties": {
          "reason": {
            "properties": {
              "code": {
                "enum": [
                  "INPUT_READ_ERROR",
                  "INPUT_TOO_LARGE",
                  "INVALID_UTF8",
                  "INVALID_JSON",
                  "DUPLICATE_JSON_KEY",
                  "INVALID_NUMBER",
                  "SCHEMA_VALIDATION_ERROR",
                  "TOO_MANY_EVENTS",
                  "UNKNOWN_EVENT_TYPE",
                  "DUPLICATE_EVENT_ID",
                  "NON_INCREASING_SEQ",
                  "DUPLICATE_ORDER_ID",
                  "DUPLICATE_FILL_ID",
                  "DUPLICATE_ADJUSTMENT_ID",
                  "NUMERIC_RANGE_EXCEEDED"
                ]
              }
            },
            "type": "object"
          }
        },
        "required": [
          "reason"
        ]
      }
    },
    {
      "if": {
        "properties": {
          "status": {
            "const": "INCOMPLETE"
          }
        }
      },
      "then": {
        "properties": {
          "reason": {
            "properties": {
              "code": {
                "enum": [
                  "STREAM_DECLARED_INCOMPLETE",
                  "SNAPSHOT_COVERAGE_GAP"
                ]
              }
            },
            "type": "object"
          }
        },
        "required": [
          "reason"
        ]
      }
    }
  ],
  "properties": {
    "schema": {
      "const": "cashinvariant.report/v1",
      "title": "Schema",
      "type": "string"
    },
    "status": {
      "enum": [
        "PASS",
        "FAIL",
        "INCOMPLETE",
        "INVALID_INPUT"
      ],
      "title": "Status",
      "type": "string"
    },
    "input_sha256": {
      "anyOf": [
        {
          "pattern": "^[0-9a-f]{64}$(?![\\s\\S])",
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "title": "Input Sha256"
    },
    "event_count": {
      "minimum": 0,
      "title": "Event Count",
      "type": "integer"
    },
    "first_violation": {
      "anyOf": [
        {
          "$ref": "#/$defs/Violation"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "first_state_mismatch": {
      "anyOf": [
        {
          "$ref": "#/$defs/StateMismatch"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "reason": {
      "anyOf": [
        {
          "$ref": "#/$defs/ReportReason"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "snapshot_evidence": {
      "anyOf": [
        {
          "$ref": "#/$defs/SnapshotEvidence"
        },
        {
          "type": "null"
        }
      ],
      "default": null
    },
    "invariant_results": {
      "anyOf": [
        {
          "items": {
            "$ref": "#/$defs/InvariantSummary"
          },
          "type": "array"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Invariant Results"
    }
  },
  "required": [
    "schema",
    "status",
    "input_sha256",
    "event_count"
  ],
  "title": "AuditReport",
  "type": "object"
}
````

## `scripts/generate_fixtures.py`

````
"""Generate the fourteen synthetic CashInvariant golden fixtures."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random


FIXTURES = Path(__file__).resolve().parents[1] / "examples" / "fixtures"


def order(qty, order_id="o1", side="BUY"):
    return dict(type="ORDER_ACCEPTED", order_id=order_id, side=side, instrument="ABC", qty=qty)


def fill(qty, price, fill_id="f1", order_id="o1"):
    return dict(type="FILL", fill_id=fill_id, order_id=order_id, qty=qty, price=price)


def fee(amount):
    return dict(type="FEE", fee_id="fee1", fill_id="f1", amount_minor=amount, currency="USD")


def adjustment(adjustment_id, amount, kind):
    return dict(type="CASH_ADJUSTMENT", adjustment_id=adjustment_id, amount_minor=amount, kind=kind)


def snapshot(cash, qty="0", fees=None):
    event = dict(
        type="ACCOUNT_SNAPSHOT", cash_minor=cash, positions={"ABC": qty} if qty != "0" else {},
        source_kind="engine_reported",
    )
    if fees is not None:
        event["fees_total_minor"] = fees
    return event


def stream(case, cash, *events, positions=None):
    return {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": f"SYNTH-CI-{case}",
            "mode": "CASH_LONG_ONLY",
            "currency": "USD",
            "currency_exponent": 2,
            "rounding": "ROUND_HALF_EVEN",
            "opening_cash_minor": cash,
            "opening_positions": positions or {},
        },
        "coverage": {"complete": True, "snapshot_policy": "after_each_financial_event"},
        "events": [
            {"seq": seq, "event_id": f"e{seq}", **event}
            for seq, event in enumerate(events, 1)
        ],
    }


def fixtures(seed):
    cash = Random(seed).randint(10_000, 20_000)
    return {
        "CI-A-valid-buy": stream("A", cash, order("2"), fill("2", "3.00"), snapshot(cash - 600, "2")),
        "CI-B-partial-fills": stream(
            "B", cash, order("3"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            fill("2", "2.50", "f2"), snapshot(cash - 700, "3"),
        ),
        "CI-C-buy-then-sell": stream(
            "C", cash, order("2"), fill("2", "3.00"), snapshot(cash - 600, "2"),
            order("2", "o2", "SELL"), fill("2", "4.00", "f2", "o2"), snapshot(cash + 200),
        ),
        "CI-D-deposit-withdraw": stream(
            "D", cash, adjustment("a1", 500, "DEPOSIT"), snapshot(cash + 500),
            adjustment("a2", -200, "WITHDRAWAL"), snapshot(cash + 300),
        ),
        "CI-E-rejected-order": stream("E", cash, dict(type="ORDER_REJECTED", order_id="o1"), snapshot(cash)),
        "CI-F-partial-then-cancel": stream(
            "F", cash, order("3"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            dict(type="ORDER_CANCELLED", order_id="o1"),
        ),
        "CI-G-cash-update-dropped": stream(
            "G", 25_000_100, order("2500"), fill("250", "100.00"), snapshot(22_500_100, "250"),
            fill("2250", "100.01", "f2"), snapshot(22_500_100, "2500"),
        ),
        "CI-H-fee-overdraft": stream(
            "H", 105, order("1"), fill("1", "1.00"), snapshot(5, "1"), fee(6), snapshot(-1, "1", 6),
        ),
        "CI-I-overfill": stream(
            "I", cash, order("2"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            fill("2", "2.00", "f2"), snapshot(cash - 600, "3"),
        ),
        "CI-J-oversell": stream(
            "J", cash, order("2", side="SELL"), fill("2", "3.00"), snapshot(cash + 600, "-1"),
            positions={"ABC": "1"},
        ),
        "CI-K-duplicate-fee": stream(
            "K", cash, order("1"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            fee(3), snapshot(cash - 203, "1", 3), fee(3), snapshot(cash - 206, "1", 6),
        ),
        "CI-L-missing-snapshot": stream(
            "L", cash, order("2"), fill("1", "2.00"), snapshot(cash - 200, "1"), fill("1", "2.00", "f2"),
        ),
        "CI-M-duplicate-event-id": stream("M", cash, order("1"), {**snapshot(cash), "event_id": "e1"}),
        "CI-N-unknown-event-type": stream("N", cash, dict(type="MARK"), snapshot(cash)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    FIXTURES.mkdir(parents=True, exist_ok=True)
    print(f"seed={args.seed}")
    for name, fixture in fixtures(args.seed).items():
        raw = (json.dumps(fixture, indent=2, sort_keys=True) + "\n").encode("utf-8")
        path = FIXTURES / f"{name}.json"
        path.write_bytes(raw)
        print(f"{sha256(raw).hexdigest()}  examples/fixtures/{path.name}")


if __name__ == "__main__":
    main()
````

## `scripts/generate_notices.py`

````
"""Regenerate THIRD_PARTY_NOTICES.md from requirements.lock and installed metadata.

Usage: .venv/bin/python scripts/generate_notices.py
"""

from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIRECT = {
    "pydantic": "Direct (runtime)",
    "streamlit": "Direct (runtime)",
    "plotly": "Direct (runtime)",
    "pytest": "Direct (development)",
    "hypothesis": "Direct (development)",
    "build": "Direct (development)",
}


def license_name(dist: metadata.Distribution) -> str:
    meta = dist.metadata
    expression = meta.get("License-Expression")
    if expression:
        return expression.strip()
    declared = (meta.get("License") or "").strip()
    if declared and "\n" not in declared and len(declared) <= 80:
        return declared
    for classifier in meta.get_all("Classifier") or []:
        if classifier.startswith("License ::"):
            return classifier.rsplit("::", 1)[-1].strip()
    return declared.splitlines()[0][:80] if declared else "See package metadata"


def main() -> None:
    pins = []
    for line in (ROOT / "requirements.lock").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            name, version = line.split("==")
            pins.append((name, version))
    rows = []
    for name, version in pins:
        dist = metadata.distribution(name)
        assert dist.version == version, f"{name}: installed {dist.version} != locked {version}"
        rows.append(f"| {name} | {version} | {DIRECT.get(name.lower(), 'Transitive')} | {license_name(dist)} |")
    content = f"""# Third-party notices

Scope: this inventory covers **all {len(pins)} packages pinned in
[requirements.lock](requirements.lock)** — the direct runtime and
development dependencies and every transitive dependency they pull in.
License names follow the metadata of the installed distributions.

Generated with `.venv/bin/python scripts/generate_notices.py`, which reads
the pins from requirements.lock and the license metadata via
`importlib.metadata`. Re-run it after any lock change.

| Package | Version | Scope | License |
| --- | --- | --- | --- |
{chr(10).join(rows)}

Pip installs these dependencies separately. Their own distribution terms
apply.
"""
    (ROOT / "THIRD_PARTY_NOTICES.md").write_text(content, encoding="utf-8")
    print(f"wrote THIRD_PARTY_NOTICES.md with {len(rows)} packages")


if __name__ == "__main__":
    main()
````
