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
