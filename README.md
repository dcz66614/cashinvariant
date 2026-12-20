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
