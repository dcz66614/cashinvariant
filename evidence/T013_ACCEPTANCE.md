# T013 S0/S1 acceptance — PASS

```text
cwd=/home/hatch/workspace/p052-establishment/P052-cashinvariant
base_commit=10e1a4ebf46188df6dd5f6e3fba0665e272991cf
start=2026-12-20T00:59:38+00:00
$ /home/hatch/workspace/p052-establishment/P052-cashinvariant/.venv/bin/python scripts/verify_s0.py --seed 20261129
exit=0
end=2026-12-20T01:01:48+00:00
```

The following gates use [PROJECT_BOOK §12](../../00_specification/PROJECT_BOOK.md#12-验证指标与验收门槛). Benchmark host: AMD EPYC 9D25 126-Core Processor, Linux-7.0.0-58-generic-x86_64-with-glibc2.39, Python 3.12.3. The benchmark times only `validate_stream` on preloaded streams with buys, fills, fees, and a final oracle-derived snapshot. P95 uses inclusive linear interpolation. Both median and P95 must meet each limit.

| Gate | Measured result | Outcome |
| --- | --- | --- |
| Full pytest suite | 288 passed, exit 0 | PASS |
| Golden fixtures, 14/14 | 14/14 CLI, 25 pytest checks | PASS |
| Independent Oracle parity, 100% of ≥1,000 streams | 1,000 streams matched at every event | PASS |
| Property tests, ≥2,000 cases | 2,000 passing examples | PASS |
| Core mutation detection, 5/5 | 5/5 | PASS |
| Valid sample false positives, 0 | 1,000 valid streams passed | PASS |
| Incomplete samples fail closed, 100% | 1,000 missing-snapshot examples passed | PASS |
| CLI status mapping, 4/4 | 4/4 observed | PASS |
| UI E2E, ≥5 paths | 8 passed, exit 0 | PASS |
| Network behavior, 0 outbound | Static scan exit 0, interception exit 0 | PASS |
| Performance, 10,000 events ≤2 s | Median 0.299 s, P95 0.327 s, all valid True | PASS |
| Performance, 100,000 events ≤10 s | Median 4.419 s, P95 4.816 s, all valid True | PASS |

Each log contains the command, timestamps, working directory, base commit, and exit code.

- [Clean environment installation](T013_INSTALL.log)
- [Full pytest](T013_PYTEST.log), [golden pytest](T013_GOLDEN_PYTEST.log), [golden batch](GOLDEN_RESULTS.md), and [CLI exits](CLI_EXIT_CODES.log)
- [Oracle parity](ORACLE_PARITY.log), [property tests](PROPERTY_TESTS.log), and [mutation results](MUTATION_RESULTS.md)
- [AppTest](UI_E2E.log), [offline scan and interception](OFFLINE_CHECK.md), and [offline HTML screenshot](SCREENSHOTS/T012-offline-HTML.png)
- [Performance transcript](T013_PERFORMANCE.log) and [raw timings](PERFORMANCE_RAW.csv)
