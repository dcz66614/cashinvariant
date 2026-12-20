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
