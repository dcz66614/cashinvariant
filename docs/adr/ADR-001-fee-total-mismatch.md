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
