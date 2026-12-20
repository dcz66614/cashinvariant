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
