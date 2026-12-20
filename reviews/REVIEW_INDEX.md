# T014 review index

Reviewed commit `c651c8027a9f22d768c05cd808706d895d3eb940`. Counts use wc -l. The two sibling references are outside this commit. See [the report](REVIEW_REPORT.md) for clause mapping and results. Running the full suite does not imply a source review of every test.

## Round 2 (T014-R2)

Reviewed commit `c85921efdc035153a1f6bdd8974f2dc076302f6b` (fixes `7143cd2`, `19dce17`, `b1b6be1`, `60912c7`, `c85921e`). See [the round-2 report](REVIEW_REPORT_R2.md). The round-1 probe block was re-run verbatim; every changed production file below was re-read in full; schemas were compared against fresh Pydantic generation; targeted edge batteries covered identity, fee-total, `none`-policy, numeric-bound and trigger-count behavior; performance used verify_s0's benchmark streams with 3 warmups + 10 runs. Unchanged files keep their round-1 coverage above.

| File | Lines |
|---|---:|
| `src/cashinvariant/cli.py` | 76 |
| `src/cashinvariant/diagnostics.py` | 257 |
| `src/cashinvariant/export.py` | 170 |
| `src/cashinvariant/invariants.py` | 309 |
| `src/cashinvariant/io.py` | 140 |
| `src/cashinvariant/report.py` | 66 |
| `src/cashinvariant/schema.py` | 230 |
| `src/cashinvariant/ui/app.py` | 193 |
| `src/cashinvariant/ui/components.py` | 113 |
| `schemas/events-v1.schema.json` | 516 |
| `schemas/report-v1.schema.json` | 654 |
| `docs/adr/ADR-001-fee-total-mismatch.md` | 39 |
| `docs/adr/ADR-002-none-policy-coverage.md` | 34 |
| `docs/adr/ADR-003-report-wire-additions.md` | 50 |
| `docs/SCHEMA.md` | 153 |
| `tests/test_review_fixes.py` | 424 |
| `THIRD_PARTY_NOTICES.md` | 63 |
| `scripts/generate_notices.py` | 69 |
| `scripts/verify_s0.py` | 323 |

## Full production source read, including both entry points and all UI modules

| File | Lines |
|---|---:|
| `src/cashinvariant/__init__.py` | 19 |
| `src/cashinvariant/__main__.py` | 7 |
| `src/cashinvariant/cli.py` | 75 |
| `src/cashinvariant/diagnostics.py` | 137 |
| `src/cashinvariant/export.py` | 166 |
| `src/cashinvariant/invariants.py` | 242 |
| `src/cashinvariant/io.py` | 119 |
| `src/cashinvariant/ledger.py` | 155 |
| `src/cashinvariant/report.py` | 39 |
| `src/cashinvariant/schema.py` | 211 |
| `src/cashinvariant/ui/__init__.py` | 1 |
| `src/cashinvariant/ui/app.py` | 153 |
| `src/cashinvariant/ui/charts.py` | 64 |
| `src/cashinvariant/ui/components.py` | 78 |

## Full schema comparison against generated models and local Draft 2020-12 checks

| File | Lines |
|---|---:|
| `schemas/events-v1.schema.json` | 515 |
| `schemas/report-v1.schema.json` | 535 |

## Full source or text read for dependency identity, presentation, contract and verification

| File | Lines |
|---|---:|
| `pyproject.toml` | 34 |
| `requirements.lock` | 52 |
| `LICENSE` | 21 |
| `THIRD_PARTY_NOTICES.md` | 17 |
| `.streamlit/config.toml` | 12 |
| `docs/SCHEMA.md` | 136 |
| `docs/LIMITATIONS.md` | 34 |
| `examples/emit_synthetic_rl_env.py` | 44 |
| `tests/oracle/reference_ledger.py` | 80 |
| `tests/property/test_oracle_parity.py` | 140 |
| `tests/mutation/test_defect_detection.py` | 84 |
| `tests/golden/test_fixtures.py` | 106 |
| `tests/e2e/test_acceptance.py` | 85 |
| `tests/e2e/test_ui_smoke.py` | 78 |

## All fixture documents parsed, event mix inspected and golden expectations run. A, G, L and M additionally audited via CLI

| File | Lines |
|---|---:|
| `examples/fixtures/CI-A-valid-buy.json` | 46 |
| `examples/fixtures/CI-B-partial-fills.json` | 65 |
| `examples/fixtures/CI-C-buy-then-sell.json` | 72 |
| `examples/fixtures/CI-D-deposit-withdraw.json` | 50 |
| `examples/fixtures/CI-E-rejected-order.json` | 32 |
| `examples/fixtures/CI-F-partial-then-cancel.json` | 52 |
| `examples/fixtures/CI-G-cash-update-dropped.json` | 65 |
| `examples/fixtures/CI-H-fee-overdraft.json` | 66 |
| `examples/fixtures/CI-I-overfill.json` | 65 |
| `examples/fixtures/CI-J-oversell.json` | 48 |
| `examples/fixtures/CI-K-duplicate-fee.json` | 86 |
| `examples/fixtures/CI-L-missing-snapshot.json` | 55 |
| `examples/fixtures/CI-M-duplicate-event-id.json` | 35 |
| `examples/fixtures/CI-N-unknown-event-type.json` | 31 |

## Targeted review of fee assertions, invariant test coverage and historical performance results

| File | Lines |
|---|---:|
| `tests/test_diagnostics.py` | 121 |
| `tests/test_invariants.py` | 131 |
| `evidence/T013_ACCEPTANCE.md` | 105 |

## External frozen references, selected sections. Book §§2, 6–14 and Plan §§4, 7, 10.1, 11 were the review focus

| File | Lines |
|---|---:|
| `../00_specification/PROJECT_BOOK.md` | 593 |
| `../00_specification/IMPLEMENTATION_PLAN.md` | 621 |
