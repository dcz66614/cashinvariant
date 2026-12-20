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
