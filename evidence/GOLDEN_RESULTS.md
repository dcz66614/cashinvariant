# T013 CLI golden batch

cwd=/home/hatch/workspace/p052-establishment/P052-cashinvariant  
base_commit=10e1a4ebf46188df6dd5f6e3fba0665e272991cf

Expected fixture inventory A–N matched: True. Matched status and exit code: 14/14. See [CLI_EXIT_CODES.log](CLI_EXIT_CODES.log) for each command and [T013_GOLDEN_PYTEST.log](T013_GOLDEN_PYTEST.log) for the independent witness and balance assertions.

| Fixture | Status | Exit | Expected status | Expected exit | Result |
| --- | --- | ---: | --- | ---: | --- |
| CI-A-valid-buy | PASS | 0 | PASS | 0 | PASS |
| CI-B-partial-fills | PASS | 0 | PASS | 0 | PASS |
| CI-C-buy-then-sell | PASS | 0 | PASS | 0 | PASS |
| CI-D-deposit-withdraw | PASS | 0 | PASS | 0 | PASS |
| CI-E-rejected-order | PASS | 0 | PASS | 0 | PASS |
| CI-F-partial-then-cancel | PASS | 0 | PASS | 0 | PASS |
| CI-G-cash-update-dropped | FAIL | 1 | FAIL | 1 | PASS |
| CI-H-fee-overdraft | FAIL | 1 | FAIL | 1 | PASS |
| CI-I-overfill | FAIL | 1 | FAIL | 1 | PASS |
| CI-J-oversell | FAIL | 1 | FAIL | 1 | PASS |
| CI-K-duplicate-fee | FAIL | 1 | FAIL | 1 | PASS |
| CI-L-missing-snapshot | INCOMPLETE | 3 | INCOMPLETE | 3 | PASS |
| CI-M-duplicate-event-id | INVALID_INPUT | 2 | INVALID_INPUT | 2 | PASS |
| CI-N-unknown-event-type | INVALID_INPUT | 2 | INVALID_INPUT | 2 | PASS |
