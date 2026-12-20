"""Run the local S0/S1 acceptance gates and write measured evidence."""

import argparse
import ast
from base64 import urlsafe_b64encode
from contextlib import redirect_stderr, redirect_stdout
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import platform
from random import Random
import re
import shlex
from statistics import median, quantiles
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import traceback

from cashinvariant import validate_stream
from cashinvariant.io import load_stream


ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
FIXTURES = ROOT / "examples" / "fixtures"
sys.path.insert(0, str(ROOT / "tests"))
from oracle.reference_ledger import replay as reference_replay

EXPECTED = dict(zip("ABCDEFGHIJKLMN", [("PASS", 0)] * 6 + [("FAIL", 1)] * 5
                    + [("INCOMPLETE", 3), ("INVALID_INPUT", 2), ("INVALID_INPUT", 2)], strict=True))
URL_PATTERN = re.compile(r"""https?://|wss?://|(?:src|href)=["']//|@import\b""", re.IGNORECASE)
NETWORK_STDLIB = {"socket", "_socket", "ssl", "http", "urllib", "ftplib", "smtplib",
                  "imaplib", "poplib", "socketserver", "xmlrpc", "telnetlib"}
APP_DEPENDENCIES = {"cashinvariant", "pydantic", "streamlit", "plotly"}
WARMUPS = 3
RUNS = 10


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save(name, content, append=False):
    with (EVIDENCE / name).open("a" if append else "w", encoding="utf-8") as file:
        file.write(content)


def run(args, artifact, append=False):
    command = [sys.executable, *args]
    start = now()
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    transcript = (
        f"{run.context}\nstart={start}\n$ {shlex.join(command)}\n"
        f"[stdout]\n{result.stdout}[stderr]\n{result.stderr}"
        f"exit={result.returncode}\nend={now()}\n"
    )
    save(artifact, transcript + "\n", append)
    return result


def passed_count(result):
    match = re.search(r"(\d+) passed", result.stdout)
    return int(match[1]) if match else 0


def passing_examples(result):
    return [int(count) for count in re.findall(r"(\d+) passing, 0 failing,", result.stdout)]


def golden_batch(directory):
    save("CLI_EXIT_CODES.log", "# T013 CLI golden batch\n\n", append=True)
    rows = []
    paths = sorted(FIXTURES.glob("*.json"))
    ids = [path.name.split("-")[1] for path in paths]
    inventory_ok = ids == list(EXPECTED)
    print(f"Golden inventory: {len(paths)} fixtures, expected IDs A–N: {inventory_ok}")
    for path, fixture_id in zip(paths, ids, strict=True):
        expected_status, expected_exit = EXPECTED.get(fixture_id, ("UNEXPECTED_FIXTURE", -1))
        report = directory / f"{path.stem}.json"
        result = run([
            "-m", "cashinvariant", "audit", str(path.relative_to(ROOT)), "--report", str(report),
            "--html", str(report.with_suffix(".html")),
        ], "CLI_EXIT_CODES.log", append=True)
        try:
            status = json.loads(report.read_text(encoding="utf-8"))["status"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"{path.name}: CLI report unavailable or invalid: {exc}")
            status = "NO_VALID_REPORT"
        ok = (status, result.returncode) == (expected_status, expected_exit)
        rows.append((path.stem, status, result.returncode, expected_status, expected_exit, ok))
    count = sum(row[-1] for row in rows)
    context = run.context.replace("\n", "  \n")
    save("GOLDEN_RESULTS.md", f"# T013 CLI golden batch\n\n{context}\n\n"
         f"Expected fixture inventory A–N matched: {inventory_ok}. Matched status and exit code: {count}/14. "
         "See [CLI_EXIT_CODES.log](CLI_EXIT_CODES.log) for each command and [T013_GOLDEN_PYTEST.log]"
         "(T013_GOLDEN_PYTEST.log) for the independent witness and balance assertions.\n\n"
         "| Fixture | Status | Exit | Expected status | Expected exit | Result |\n"
         "| --- | --- | ---: | --- | ---: | --- |\n" + "".join(
             f"| {name} | {status} | {exit_code} | {expected} | {expected_exit} | {'PASS' if ok else 'FAIL'} |\n"
             for name, status, exit_code, expected, expected_exit, ok in rows
         ))
    return inventory_ok and count == len(EXPECTED), rows


def offline_scan(directory):
    problems = []
    sources = sorted((ROOT / "src").rglob("*.py")) + [ROOT / ".streamlit/config.toml"]
    reports = sorted(directory.glob("*.html"))
    for path in [*sources, *reports]:
        source = path.read_text(encoding="utf-8")
        if URL_PATTERN.search(source):
            problems.append(f"External URL or remote resource directive: {path.name}")
        if path.suffix != ".py":
            continue
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ImportFrom) and not node.level:
                imports = [node.module]
            elif isinstance(node, ast.Import):
                imports = [alias.name for alias in node.names]
            else:
                continue
            for module in imports:
                root = module.split(".")[0]
                if root in NETWORK_STDLIB or root not in (sys.stdlib_module_names | APP_DEPENDENCIES):
                    problems.append(f"Network or undeclared import: {path.name}:{node.lineno}: {module}")
    config = (ROOT / ".streamlit/config.toml").read_text(encoding="utf-8")
    if not re.search(r"^gatherUsageStats\s*=\s*false\s*$", config, re.MULTILINE):
        problems.append("Streamlit telemetry opt-out missing")
    if len(reports) != len(EXPECTED):
        problems.append("Missing golden HTML exports")
    print(f"Searched {len(sources)} source/config files and {len(reports)} generated HTML exports "
          "for external URLs and resource directives.")
    print("Checked Python import roots and telemetry opt-out.")
    print("\n".join(problems) if problems else "No matches or disallowed imports.")
    return not problems


def benchmark_stream(count, seed):
    rng = Random(seed)
    account = {"account_id": "BENCHMARK", "mode": "CASH_LONG_ONLY", "currency": "USD",
               "currency_exponent": 2, "rounding": "ROUND_HALF_EVEN",
               "opening_cash_minor": count * 500, "opening_positions": {}}
    events = []

    def compact_id(number):
        # Keep the full 100,000-event JSON stream within the loader's 10 MiB cap.
        return urlsafe_b64encode(number.to_bytes(3, "big")).decode("ascii").lstrip("A") or "A"

    def add(event_type, **fields):
        seq = len(events) + 1
        events.append(dict(seq=seq, event_id=compact_id(seq), type=event_type, **fields))

    for index in range((count - 1) // 7):
        key = compact_id(index)
        add("ORDER_ACCEPTED", order_id=key, side="BUY", instrument="A", qty="5")
        for fill in range(5):
            fill_id = f"{key}{fill}"
            add("FILL", order_id=key, fill_id=fill_id, qty="1", price=str(rng.randint(1, 4)))
        add("FEE", fee_id=key, fill_id=f"{key}4", amount_minor=rng.randint(0, 5), currency="USD")
    for index in range(count - 1 - len(events)):
        add("CASH_ADJUSTMENT", adjustment_id=str(index), amount_minor=10, kind="DEPOSIT")

    document = {"schema": "cashinvariant.events/v1", "account": account,
                "coverage": {"complete": True, "snapshot_policy": "end_of_stream"}, "events": events}
    state = reference_replay(document)
    add("ACCOUNT_SNAPSHOT", cash_minor=state.cash_minor, fees_total_minor=state.fees_total_minor,
        positions={name: format(qty, "f") for name, qty in state.positions.items()},
        source_kind="engine_reported")
    return load_stream(json.dumps(document, separators=(",", ":")).encode())


def benchmark(seed):
    results = []
    with (EVIDENCE / "PERFORMANCE_RAW.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["events", "phase", "run", "seconds", "status",
                         "median_seconds", "p95_seconds", "limit_seconds", "gate"])
        for count, limit in ((10_000, 2), (100_000, 10)):
            stream = benchmark_stream(count, seed)
            samples = []
            valid = True
            for phase, repeat in (("warmup", WARMUPS), ("measured", RUNS)):
                for index in range(1, repeat + 1):
                    start = perf_counter()
                    report = validate_stream(stream)
                    elapsed = perf_counter() - start
                    valid &= report.status == "PASS" and report.event_count == count
                    writer.writerow([count, phase, index, f"{elapsed:.9f}", report.status, "", "", "", ""])
                    if phase == "measured":
                        samples.append(elapsed)
                    del report
            middle, p95 = median(samples), quantiles(samples, n=100, method="inclusive")[94]
            ok = valid and middle <= limit and p95 <= limit
            writer.writerow([count, "summary", "", "", "", f"{middle:.9f}", f"{p95:.9f}",
                             limit, "PASS" if ok else "FAIL"])
            file.flush()
            results.append((count, limit, middle, p95, valid, ok))
            print(f"{count:,} events: median {middle:.3f}s, P95 {p95:.3f}s, "
                  f"all reports PASS: {valid}, gate {'PASS' if ok else 'FAIL'}", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    invocation = shlex.join([sys.executable, *sys.argv])
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    run.context = f"cwd={ROOT}\nbase_commit={commit}"
    started = now()
    flags = ["-m", "pytest", "-q"]
    suite = run(flags, "T013_PYTEST.log")
    golden = run([*flags, "tests/golden"], "T013_GOLDEN_PYTEST.log")
    property_flags = [*flags, "--hypothesis-show-statistics"]
    parity = run([*property_flags, "tests/property/test_oracle_parity.py::test_valid_stream_matches_oracle_at_every_event"],
                 "ORACLE_PARITY.log")
    properties = run([*property_flags, "tests/property"], "PROPERTY_TESTS.log", append=True)
    mutation = run([*flags, "-v", "tests/mutation"], "T013_MUTATION.log")
    save("MUTATION_RESULTS.md", "# T013 accounting mutation detection\n\n"
         f"{passed_count(mutation)}/5 scenarios detected with a passing unmodified control for each. "
         f"pytest exit {mutation.returncode}. [Command and raw results](T013_MUTATION.log).\n")
    ui = run([*flags, "-v", "tests/e2e", "-k", "not without_network"], "UI_E2E.log", append=True)
    offline = run([*flags, "-s", "tests/e2e/test_acceptance.py::test_cli_and_ui_without_network"],
                  "T013_OFFLINE.log")

    start = now()
    scan_text = io.StringIO()
    with TemporaryDirectory(prefix="cashinvariant-s0-") as path, redirect_stdout(scan_text):
        try:
            batch_ok, cli_rows = golden_batch(Path(path))
            scan_ok = offline_scan(Path(path))
        except Exception:
            traceback.print_exc(file=scan_text)
            batch_ok, cli_rows, scan_ok = False, [], False
    save("OFFLINE_CHECK.md", "# T013 offline check\n\n```text\n"
         f"{run.context}\nstart={start}\n$ {invocation}\n{scan_text.getvalue()}"
         f"scan_exit={int(not scan_ok)}\nend={now()}\n```\n\n"
         f"Socket/DNS interception test exit {offline.returncode}. "
         "[Raw interception log](T013_OFFLINE.log). "
         "[Offline browser capture from T012](SCREENSHOTS/T012-offline-HTML.png).\n")

    print("Benchmarking validate_stream (three warmups and ten timed runs per size).", flush=True)
    start = now()
    cpu = platform.processor()
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        cpu = next((line.split(":", 1)[1].strip() for line in cpuinfo.read_text().splitlines()
                    if line.startswith("model name")), cpu)
    timing_text = io.StringIO()
    with redirect_stdout(timing_text), redirect_stderr(timing_text):
        try:
            timing = benchmark(args.seed)
        except Exception:
            traceback.print_exc()
            timing = []
    timing_ok = len(timing) == 2 and all(row[-1] for row in timing)
    save("T013_PERFORMANCE.log", f"{run.context}\nstart={start}\n$ {invocation}\n"
         f"CPU={cpu}\nOS={platform.platform()}\nPython={platform.python_version()}\n"
         f"warmups={WARMUPS}\nmeasured_runs={RUNS}\n{timing_text.getvalue()}"
         f"benchmark_exit={int(not timing_ok)}\nend={now()}\n")

    cli_codes = {row[2] for row in cli_rows if row[-1]}
    count = sum(row[-1] for row in cli_rows)
    oracle_cases = sum(passing_examples(parity))
    property_counts = passing_examples(properties)
    complete_cases, incomplete_cases = property_counts if len(property_counts) == 2 else (0, 0)
    property_ok = properties.returncode == 0 and passed_count(properties) == 2
    gate_rows = [
        ("Full pytest suite", f"{passed_count(suite)} passed, exit {suite.returncode}", suite.returncode == 0),
        ("Golden fixtures, 14/14", f"{count}/14 CLI, {passed_count(golden)} pytest checks",
         batch_ok and golden.returncode == 0),
        ("Independent Oracle parity, 100% of ≥1,000 streams", f"{oracle_cases:,} streams matched at every event",
         parity.returncode == 0 and passed_count(parity) == 1 and oracle_cases >= 1000),
        ("Property tests, ≥2,000 cases", f"{sum(property_counts):,} passing examples",
         property_ok and complete_cases + incomplete_cases >= 2000),
        ("Core mutation detection, 5/5", f"{passed_count(mutation)}/5",
         mutation.returncode == 0 and passed_count(mutation) == 5),
        ("Valid sample false positives, 0", f"{complete_cases:,} valid streams passed",
         property_ok and complete_cases >= 1000),
        ("Incomplete samples fail closed, 100%", f"{incomplete_cases:,} missing-snapshot examples passed",
         property_ok and incomplete_cases >= 1000),
        ("CLI status mapping, 4/4", f"{len(cli_codes)}/4 observed", batch_ok and cli_codes == {0, 1, 2, 3}),
        ("UI E2E, ≥5 paths", f"{passed_count(ui)} passed, exit {ui.returncode}",
         ui.returncode == 0 and passed_count(ui) >= 5),
        ("Network behavior, 0 outbound", f"Static scan exit {int(not scan_ok)}, interception exit {offline.returncode}",
         scan_ok and offline.returncode == 0 and passed_count(offline) == 1),
    ]
    for size, limit in ((10_000, 2), (100_000, 10)):
        result = next((row for row in timing if row[0] == size), None)
        observed = (f"Median {result[2]:.3f} s, P95 {result[3]:.3f} s, all valid {result[4]}"
                    if result else "No complete measurement")
        gate_rows.append((f"Performance, {size:,} events ≤{limit} s", observed, bool(result and result[-1])))
    success = all(row[-1] for row in gate_rows)
    save("T013_ACCEPTANCE.md", f"# T013 S0/S1 acceptance — {'PASS' if success else 'FAIL'}\n\n"
         f"```text\n{run.context}\nstart={started}\n$ {invocation}\n"
         f"exit={int(not success)}\nend={now()}\n```\n\n"
         "The following gates use [PROJECT_BOOK §12](../../00_specification/PROJECT_BOOK.md#12-验证指标与验收门槛). "
         f"Benchmark host: {cpu}, {platform.platform()}, Python {platform.python_version()}. "
         "The benchmark times only `validate_stream` on preloaded streams with buys, fills, fees, "
         "and a final oracle-derived snapshot. P95 uses inclusive linear interpolation. Both median and P95 "
         "must meet each limit.\n\n"
         "| Gate | Measured result | Outcome |\n| --- | --- | --- |\n" + "".join(
             f"| {gate} | {observed} | {'PASS' if ok else 'FAIL'} |\n" for gate, observed, ok in gate_rows
         ) + "\nEach log contains the command, timestamps, working directory, base commit, and exit code.\n\n"
         "- [Clean environment installation](T013_INSTALL.log)\n"
         "- [Full pytest](T013_PYTEST.log), [golden pytest](T013_GOLDEN_PYTEST.log), "
         "[golden batch](GOLDEN_RESULTS.md), and [CLI exits](CLI_EXIT_CODES.log)\n"
         "- [Oracle parity](ORACLE_PARITY.log), [property tests](PROPERTY_TESTS.log), "
         "and [mutation results](MUTATION_RESULTS.md)\n"
         "- [AppTest](UI_E2E.log), [offline scan and interception](OFFLINE_CHECK.md), "
         "and [offline HTML screenshot](SCREENSHOTS/T012-offline-HTML.png)\n"
         "- [Performance transcript](T013_PERFORMANCE.log) and [raw timings](PERFORMANCE_RAW.csv)\n")
    print(timing_text.getvalue(), end="")
    print(f"T013 {'PASS' if success else 'FAIL'}. See evidence/T013_ACCEPTANCE.md.")
    return int(not success)


if __name__ == "__main__":
    sys.exit(main())
