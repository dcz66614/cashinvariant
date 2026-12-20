# T001 Environment Evidence — CashInvariant (P052)

- **Task:** T001 — 环境发现与工程骨架 (IMPLEMENTATION_PLAN.md §4, T001)
- **Run date:** 2026-12-19 (acceptance run 17:47:02Z)
- **Branch:** `task/T001`
- **Base / rollback commit:** `27e7059831bedb0a42ca74a405bbac963571f65d` ("P052 base: empty repo before T001")
- **T001 commit:** the commit that adds this file (see `git log` on `task/T001`); recorded in the coordinator handoff report.
- **Resumption note:** T001 skeleton files were created 2026-12-16 and left uncommitted when a system execution-risk notice stopped the task on 2026-12-18. Sam approved resuming T001 on 2026-12-19 17:39 GMT; the install, lock freeze, acceptance run, and this evidence were completed under that approval. No skeleton source was changed during resumption.

## 1. Environment (measured)

| Item | Value |
|---|---|
| OS | Linux-7.0.0-58-generic-x86_64-with-glibc2.39 (`Linux htch-runtime 7.0.0-58-generic #1 SMP PREEMPT_DYNAMIC Thu Dec 17 13:49:52 UTC 2026 x86_64`) |
| Python | 3.12.3 (main, Aug 31 2026, 10:18:26) [GCC 13.3.0] |
| pip | 24.0 (from the project `.venv`) |
| Virtualenv | `.venv/` created fresh 2026-12-19 with `python3.12 -m venv .venv` (clean environment; the pre-existing `.venv` from 2026-12-16 was no longer present) |
| Install command | `python -m pip install -e ".[dev]"` — exit 0, full log in `evidence/T001_install.log` |
| `pip check` | exit 0 — "No broken requirements found." |

## 2. Dependency freeze

`requirements.lock` (47 pinned packages, resolved 2026-12-19T17:46:58Z on Python 3.12.3). Direct dependencies as resolved:

| Package | Locked version | Declared in `pyproject.toml` |
|---|---|---|
| pydantic | 2.14.4 | `pydantic>=2,<3` |
| streamlit | 1.68.0 | `streamlit>=1,<2` |
| plotly | 6.9.0 | `plotly>=6,<7` |
| pytest (dev) | 9.2.0 | `pytest` |
| hypothesis (dev) | 6.177.1 | `hypothesis>=6,<7` |
| build (dev) | 1.6.1 | `build` |

All other lock entries are transitive dependencies. Reproduce with:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install -e . --no-deps
```

## 3. Acceptance commands (all exit 0)

Full transcript: `evidence/T001_acceptance.log` (run 2026-12-19T17:47:02Z, `python` = `.venv/bin/python`).

| Command | Exit | Key output |
|---|---|---|
| `python --version` | 0 | `Python 3.12.3` |
| `python -m pip --version` | 0 | `pip 24.0 from .../.venv/lib/python3.12/site-packages/pip (python 3.12)` |
| `python -m compileall src` | 0 | `src/cashinvariant/__init__.py` and `__main__.py` compiled |
| `python -m pip install -e ".[dev]"` | 0 | `Successfully installed cashinvariant-0.1.0` (all requirements satisfied) |
| `python -m cashinvariant --help` | 0 | usage printed; `audit` subcommand listed |

Completion definition check: clean-environment install succeeded in the fresh `.venv` (§1), and `python -m cashinvariant --help` returns 0. **T001 acceptance: PASS.**

## 4. Delivered files

| File | Bytes | SHA-256 |
|---|---|---|
| `pyproject.toml` | 702 | `ee4793d3ae2694c415b448adb2001115755f3a3e5ed2769b661cd00bdff09715` |
| `requirements.lock` | 1184 | `6ff8ed81ff9d920dac25b3c4e47350c4c7d30d52a44b070082bf7eb1afd70e89` |
| `README.md` | 1255 | `0693ea030f180800b471bf247bd8583550b968bee8a052b75876dacba13e5e69` |
| `src/cashinvariant/__init__.py` | 937 | `d0ff1b3bed6bdad58c068ca99afa450787395e75d09a82a518b3c6425311c955` |
| `src/cashinvariant/__main__.py` | 1754 | `6059efb7fbe3a677059d395f1692ba07dab7d39f329e3734c2b95e32e9029ded` |
| `.gitignore` | 105 | (supporting file; ignores `.venv/`, `__pycache__/`, `*.egg-info/`, build outputs) |
| `evidence/T001_ENVIRONMENT.md` | — | this file |
| `evidence/T001_install.log` | 19061 | full first-install transcript |
| `evidence/T001_acceptance.log` | 9431 | acceptance-command transcript with exit codes |

Forbidden files per the task card (`schemas/`, `tests/oracle/`, `ledger.py`, `invariants.py`) were not created or modified; they do not exist yet and belong to later tasks.

## 5. Known limitations

- The `audit` subcommand is a T001 placeholder: it prints `cashinvariant audit: not implemented in T001 (implemented in T010)` to stderr and exits 2. No validation logic exists yet; none is faked.
- No tests exist yet (first tests land in T002+); `pytest` is installed but there is nothing to run in T001.
- Environment evidence covers this Linux VM only. Windows installation is documented in `README.md` but was not executed in T001 (NOT_TESTED).
- `pyproject.toml` keeps version ranges for direct dependencies; exact reproducibility is provided by `requirements.lock` (§2), matching the P050 convention.

## 6. Rollback

Restore base commit `27e7059831bedb0a42ca74a405bbac963571f65d` to undo T001 entirely. T002 must not start from any state other than the merged T001 commit.
