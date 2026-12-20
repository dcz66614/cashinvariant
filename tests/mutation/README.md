# Defect mutation harness

Each test audits a valid synthetic baseline, mutates its event or snapshot
payload, then runs the same loader and validator again. The second audit must
return `FAIL` with the targeted violation code.

| Mutation | Input change | Expected violation |
| --- | --- | --- |
| Dropped cash deduction | Keep the purchase snapshot's cash at the opening balance | `CASH_MISMATCH` |
| Stale position | Keep the purchase snapshot's positions at the opening inventory | `POSITION_MISMATCH` |
| Duplicate fee | Repeat a fee with a fresh event ID and the original fee ID | `INVALID_FEE_ASSOCIATION` |
| Overfill | Reduce the accepted quantity below the existing fill | `OVERFILL` |
| Oversell | Increase both the sell order and its fill beyond available inventory | `POSITION_LIMIT_BREACH` |

The duplicate-fee and oversell tests recompute the final snapshot with the
test oracle. The overfill leaves the original fill and snapshot balances
intact. These three mutations must fail even when every snapshot agrees with
the replayed balances.

Run the harness with `.venv/bin/python -m pytest -q tests/mutation`.
