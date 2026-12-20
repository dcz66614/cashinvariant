# REVIEW_PACK_02 — P052 CashInvariant 1.0.2 (T018 freeze source, verbatim)

Generated for the T018 re-freeze. Every file below is reproduced
verbatim from the freeze tree; the SHA-256 column is authoritative
and matches `release/RELEASE_MANIFEST.json` in source-release.zip.
Coverage rule and exclusions: see `reviews/PACK_INDEX.md`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `scripts/verify_release.py` | 9021 | `d63ea88e26da2f84bb3e19b10d27f85e44322df85cb85aa7bb9d3755ffee5857` |
| `scripts/verify_s0.py` | 16881 | `83ab63077d5dd04152814bf9c6af828219ead0a7267ca65c8ffe7ed1ce3007f3` |
| `src/cashinvariant/__init__.py` | 725 | `d0ec3b301feb41a58d8c12bdca8a8f82ff2ce008aff5307f2a50b42c59e4b428` |
| `src/cashinvariant/__main__.py` | 142 | `d8276f3f0432800f8ee8a455c2215664d05d8f7cee2bcb94ad478f4484c610a2` |
| `src/cashinvariant/cli.py` | 3070 | `89bcb05764fcd5517d7201841f6acde4e8211e9eff8d9b1791b3af025f8b8f5b` |
| `src/cashinvariant/diagnostics.py` | 16540 | `4c73f8661c273477b707b69e4e58f0898de3f9e8c897dc88d1b86c27fa0fa769` |
| `src/cashinvariant/export.py` | 7320 | `5cb63d9c359ebfbcce7243474dd08838b37795142bbfea8933e134466a271ecb` |
| `src/cashinvariant/fixtures/CI-A-valid-buy.json` | 921 | `c11f3f0593f375cfccb1f3e4bba0f2aeef1befacf2793ad6e0fbda70df61e441` |
| `src/cashinvariant/fixtures/CI-B-partial-fills.json` | 1285 | `1ad3f0b18202917e1248518c11e00580bae549276845d576ac3c302ba009a3b4` |
| `src/cashinvariant/fixtures/CI-C-buy-then-sell.json` | 1434 | `404d4ab06af9e4617e45fd1d48251880e5cd3d27e0d93d5ae926d9c21dd6f5ec` |
| `src/cashinvariant/fixtures/CI-D-deposit-withdraw.json` | 1072 | `a354743b58d7d3cbcdea18466d2d8f6453918d73eab733f504104c41ac762d9e` |
| `src/cashinvariant/fixtures/CI-E-rejected-order.json` | 668 | `77642c9a6f63705d48ca9999169807cda0647b112475780f0039feae6a59ebe1` |
| `src/cashinvariant/fixtures/CI-F-partial-then-cancel.json` | 1031 | `fca09f5d5ca709f4d286507e498e8694a0a65023e2a8262f69a332119469fc02` |

## `scripts/verify_release.py`

````
#!/usr/bin/env python3
"""Independent release-identity verifier for P052 CashInvariant.

Run inside the extracted source-release.zip directory:

    python scripts/verify_release.py [--bundle-sha256 <hex>]

Standard library only. It closes the release identity chain without git:

(a) the extracted member set equals manifest "files" plus the two
    self-excluded identity files (release/RELEASE_MANIFEST.json and
    SHA256SUMS.txt), allowing only the declared binary artifacts as
    extra files when the reviewer places them next to the extraction;
(b) every manifest file's SHA-256 and byte count match the manifest;
(c) every manifest file's git blob hash, recomputed locally as
    sha1("blob <len>\\0" + content), matches the manifest "git_blob";
(d) the git tree hash recomputed from all manifest blobs (files plus
    excluded_from_zip) equals the manifest "freeze_tree", so the
    extracted sources are exactly the frozen git tree;
(e) the manifest SHA-256 recorded in SHA256SUMS.txt matches the
    manifest on disk, and the wheel/sdist lines agree with the
    manifest "artifacts";
(f) when the wheel, sdist or git bundle are present in ./release, the
    current directory or the parent directory, their SHA-256 values
    are checked (the bundle against --bundle-sha256 when supplied).

Exit code 0 means every check passed.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

MANIFEST_REL = "release/RELEASE_MANIFEST.json"
SUMS_REL = "SHA256SUMS.txt"


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blob_hash(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\x00"
    return hashlib.sha1(header + data).hexdigest()


def tree_hash(entries):
    """Recompute a git tree hash from (path, mode, blob_hex) entries."""
    # Build a nested dict: name -> ("blob", mode, hex) or ("tree", dict).
    root = {}
    for path, mode, blob in entries:
        parts = path.split("/")
        node = root
        for part in parts[:-1]:
            if part not in node:
                node[part] = ("tree", {})
            node = node[part][1]
        node[parts[-1]] = ("blob", mode, blob)

    def sort_key(item):
        name, value = item
        return name + "/" if value[0] == "tree" else name

    def hash_node(node):
        body = b""
        for name, value in sorted(node.items(), key=sort_key):
            if value[0] == "tree":
                child = hash_node(value[1])
                body += b"40000 " + name.encode("utf-8") + b"\x00" + bytes.fromhex(child)
            else:
                body += value[1].encode("ascii") + b" " + name.encode("utf-8") + b"\x00" + bytes.fromhex(value[2])
        header = b"tree " + str(len(body)).encode("ascii") + b"\x00"
        return hashlib.sha1(header + body).hexdigest()

    return hash_node(root)


def list_members(root: Path):
    members = []
    for path in sorted(root.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(root).as_posix()
        if "__pycache__" in rel.split("/") or rel.endswith((".pyc", ".pyo")):
            continue
        members.append(rel)
    return members


def find_artifact(root: Path, rel_path: str):
    name = Path(rel_path).name
    candidates = [
        root / rel_path,
        root / "release" / name,
        root / name,
        root.parent / name,
        root.parent / "release" / name,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="extracted release directory (default: cwd)")
    parser.add_argument("--manifest", default=MANIFEST_REL)
    parser.add_argument("--bundle-sha256", default=None,
                        help="expected SHA-256 of the git bundle, from the R3 review package")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    results = []

    def report(check, ok, detail):
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] ({check}) {detail}")

    manifest_path = root / args.manifest
    if not manifest_path.is_file():
        print(f"VERIFY_RELEASE: FAIL manifest not found: {manifest_path}")
        return 1
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    files = {entry["path"]: entry for entry in manifest["files"]}
    excluded = {entry["path"]: entry for entry in manifest.get("excluded_from_zip", [])}
    self_excluded = list(manifest.get("self_excluded", [MANIFEST_REL, SUMS_REL]))
    bundle_rel = manifest.get("bundle", {}).get("path", "release/P052-cashinvariant.bundle")
    zip_rel = manifest.get("zip", {}).get("path", "release/source-release.zip")
    allowed_extras = set(excluded) | {bundle_rel, zip_rel}

    # (a) member set
    members = list_members(root)
    expected = set(files) | set(self_excluded)
    missing = sorted(expected - set(members))
    extras = sorted(set(members) - expected - allowed_extras)
    ok_a = not missing and not extras
    detail_a = f"members={len(members)} expected={len(expected)}"
    if missing:
        detail_a += f" missing={missing}"
    if extras:
        detail_a += f" unexpected={extras}"
    report("a", ok_a, detail_a)

    # (b) sha256 + size, (c) git blob hash
    bad_b, bad_c = [], []
    for rel, entry in sorted(files.items()):
        path = root / rel
        if not path.is_file():
            bad_b.append(rel)
            bad_c.append(rel)
            continue
        data = path.read_bytes()
        if sha256_hex(data) != entry["sha256"] or len(data) != entry["bytes"]:
            bad_b.append(rel)
        if blob_hash(data) != entry["git_blob"]:
            bad_c.append(rel)
    report("b", not bad_b, f"sha256/bytes checked={len(files)}" + (f" mismatches={bad_b}" if bad_b else ""))
    report("c", not bad_c, f"git blob hashes checked={len(files)}" + (f" mismatches={bad_c}" if bad_c else ""))

    # (d) freeze tree recomputation from manifest blobs
    entries = [(e["path"], e.get("mode", "100644"), e["git_blob"]) for e in manifest["files"]]
    entries += [(e["path"], e.get("mode", "100644"), e["git_blob"]) for e in manifest.get("excluded_from_zip", [])]
    recomputed = tree_hash(entries)
    ok_d = recomputed == manifest["freeze_tree"]
    report("d", ok_d, f"recomputed_tree={recomputed} freeze_tree={manifest['freeze_tree']} "
                       f"freeze_commit={manifest['freeze_commit']}")

    # (e) SHA256SUMS agreement
    sums_path = root / SUMS_REL
    bad_e = []
    sums = {}
    if not sums_path.is_file():
        bad_e.append(f"{SUMS_REL} missing")
    else:
        for line in sums_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            digest, _, rel = line.partition("  ")
            if not rel:
                digest, _, rel = line.partition(" ")
            sums[rel.lstrip("*")] = digest
        if sums.get(MANIFEST_REL) != sha256_hex(manifest_bytes):
            bad_e.append("manifest sha256 in SHA256SUMS.txt does not match manifest on disk")
        for artifact in manifest.get("artifacts", []):
            if sums.get(artifact["path"]) != artifact["sha256"]:
                bad_e.append(f"SHA256SUMS.txt line for {artifact['path']} disagrees with manifest artifacts")
    report("e", not bad_e, "SHA256SUMS.txt agrees with manifest" if not bad_e else "; ".join(bad_e))

    # (f) binary artifacts when present
    bad_f, notes_f = [], []
    for artifact in manifest.get("artifacts", []):
        found = find_artifact(root, artifact["path"])
        if found is None:
            notes_f.append(f"{artifact['path']}: not present, skipped")
        elif sha256_hex(found.read_bytes()) != artifact["sha256"]:
            bad_f.append(f"{artifact['path']}: sha256 mismatch at {found}")
        else:
            notes_f.append(f"{artifact['path']}: sha256 OK ({found})")
    bundle_found = find_artifact(root, bundle_rel)
    if bundle_found is None:
        notes_f.append(f"{bundle_rel}: not present, skipped")
    else:
        actual = sha256_hex(bundle_found.read_bytes())
        if args.bundle_sha256:
            if actual != args.bundle_sha256:
                bad_f.append(f"bundle sha256 mismatch: actual={actual}")
            else:
                notes_f.append(f"bundle sha256 OK ({bundle_found})")
        else:
            notes_f.append(f"bundle present, sha256={actual} (pass --bundle-sha256 to enforce)")
    report("f", not bad_f, "; ".join(notes_f + bad_f))

    passed = all(results)
    print(f"VERIFY_RELEASE: {'PASS' if passed else 'FAIL'} "
          f"project={manifest.get('project')} version={manifest.get('package_version')} "
          f"freeze_commit={manifest['freeze_commit']} files={len(files)}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
````

## `scripts/verify_s0.py`

````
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
````

## `src/cashinvariant/__init__.py`

````
"""CashInvariant: independent cash-position conservation validator.

CashInvariant replays a normalized ``cashinvariant.events/v1`` event stream
(orders, partial fills, fees, cash adjustments and account snapshots) in a
shadow ledger and compares the recomputed cash and position state against
the snapshots reported by the trading engine. It reports ``PASS``, ``FAIL``,
``INCOMPLETE`` or ``INVALID_INPUT`` together with the first event that
violates a conservation invariant.

Specification: PROJECT_BOOK.md 1.0.2 (P052, SPEC_FROZEN; CONTRACT_AMENDMENT_1.0.2).

"""

from .diagnostics import validate_stream
from .report import AuditReport

__version__ = "1.0.2"

__all__ = ["AuditReport", "__version__", "validate_stream"]
````

## `src/cashinvariant/__main__.py`

````
"""Run the CashInvariant command line as a Python module."""

from .cli import main


if __name__ == "__main__":
    raise SystemExit(main())
````

## `src/cashinvariant/cli.py`

````
"""Command-line interface for local CashInvariant audits."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from .diagnostics import validate_stream
from .invariants import unavailable_results
from .io import InvalidInputError, load_stream
from .report import AuditReport, serialize_report
from .schema import ReportReason, SnapshotEvidence


EXIT_CODES = {"PASS": 0, "FAIL": 1, "INVALID_INPUT": 2, "INCOMPLETE": 3}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cashinvariant",
        description="CashInvariant: independent cash-position conservation validator for trading simulation accounts.",
    )
    subparsers = parser.add_subparsers(dest="command")
    audit = subparsers.add_parser("audit", help="Audit a cashinvariant.events/v1 JSON event stream.")
    audit.add_argument("input", type=Path, help="Path to the events JSON file.")
    audit.add_argument("--report", type=Path, required=True, metavar="PATH", help="Path for the JSON audit report.")
    audit.add_argument("--html", type=Path, metavar="PATH", help="Path for a standalone HTML audit report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    if args.html is not None and args.report.resolve() == args.html.resolve():
        parser.error("--report and --html need separate paths")

    try:
        stream = load_stream(args.input)
    except InvalidInputError as exc:
        print(f"cashinvariant audit: {str(args.input)!r}: {exc}", file=sys.stderr)
        stream = None
        report = AuditReport(
            schema="cashinvariant.report/v1",
            status="INVALID_INPUT",
            event_count=0,
            input_sha256=exc.input_sha256,
            reason=ReportReason(code=exc.code, message=str(exc)),
            invariant_results=unavailable_results(),
            trace_summary=[],
            snapshot_evidence=SnapshotEvidence(source_kinds=[], independent_external_proof=False),
        )
    else:
        report = validate_stream(stream)

    outputs = [(args.report, serialize_report(report) + "\n")]
    if args.html is not None:
        from .export import render_html

        outputs.append((args.html, render_html(report, stream)))
    for destination, payload in outputs:
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=destination.parent) as directory:
                staged_report = Path(directory) / "report"
                staged_report.write_bytes(payload.encode("utf-8"))
                staged_report.replace(destination)
        except OSError as exc:
            print(f"cashinvariant audit: could not write report {str(destination)!r}: {exc.strerror}", file=sys.stderr)
            return EXIT_CODES["INVALID_INPUT"]

    print(f"{report.status} ({report.event_count} events)")
    return EXIT_CODES[report.status]
````

## `src/cashinvariant/diagnostics.py`

````
"""Validate a local event stream and locate the earliest failure and mismatch."""

from decimal import Decimal
from hashlib import sha256
import json
from typing import Sequence

from .invariants import (
    InvariantResult, _evaluate_invariants, id_label, identity_error, position_strings,
    positions_match, seq_label, structural_reason, unavailable_results,
)
from .ledger import FINANCIAL_TYPES, TraceStep, _add_quantity, replay
from .report import AuditReport, AuditTotals, TraceSummaryRow
from .schema import (
    AccountSnapshot, CashAdjustment, EventStream, Fee, Fill, OrderAccepted, OrderEvent,
    ReportReason, SnapshotEvidence, StateMismatch,
)

# Supported magnitude for notionals and cash amounts, in minor units (P1-5).
MAX_MINOR_MAGNITUDE = 10**30

_SNAPSHOT_KINDS = ("engine_reported", "engine_calculated", "exporter_normalized")


def _bound_ints(value):
    """Replace ints too large to stringify with a deterministic marker."""
    if type(value) is int:
        if abs(value).bit_length() > 14000:
            magnitude = abs(value)
            return {"$oversized_int": {
                "sign": -1 if value < 0 else 1,
                "bits": magnitude.bit_length(),
                "sha256": sha256(
                    magnitude.to_bytes((magnitude.bit_length() + 7) // 8, "big")
                ).hexdigest(),
            }}
        return value
    if isinstance(value, dict):
        return {key: _bound_ints(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_bound_ints(item) for item in value]
    return value


def _canonical_digest(stream: EventStream) -> str | None:
    """Digest the canonical JSON form, total for any programmatic stream.

    Ints beyond the supported bound are replaced by a bounded marker so
    serialization cannot hit Python's int-to-string digit limit; streams
    within bounds digest exactly as before. Returns None if the stream
    cannot be serialized at all (structurally corrupted programmatic
    input), which the report schema permits.
    """
    try:
        payload = _bound_ints(stream.model_dump(mode="json", warnings=False))
        canonical = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
    except Exception:
        return None
    return sha256(canonical).hexdigest()


def _numeric_range_reason(stream: EventStream) -> ReportReason | None:
    """Reject magnitudes the report cannot represent, before replay."""
    account = stream.account
    if not 0 <= account.currency_exponent <= 18:
        return ReportReason(
            code="NUMERIC_RANGE_EXCEEDED",
            message="currency_exponent is outside the supported range 0..18",
        )
    if abs(account.opening_cash_minor) > MAX_MINOR_MAGNITUDE:
        return ReportReason(
            code="NUMERIC_RANGE_EXCEEDED", message="Opening cash exceeds the supported magnitude 10^30 minor units",
        )
    for event in stream.events:
        if abs(event.seq) > MAX_MINOR_MAGNITUDE:
            return ReportReason(
                code="NUMERIC_RANGE_EXCEEDED",
                message=f"Event {id_label(event.event_id)} has a sequence beyond the supported magnitude 10^30",
            )
        exceeded = False
        if isinstance(event, (Fee, CashAdjustment)):
            exceeded = exceeded or abs(event.amount_minor) > MAX_MINOR_MAGNITUDE
        elif isinstance(event, AccountSnapshot):
            exceeded = exceeded or abs(event.cash_minor) > MAX_MINOR_MAGNITUDE or (
                event.fees_total_minor is not None and abs(event.fees_total_minor) > MAX_MINOR_MAGNITUDE
            )
        elif isinstance(event, Fill):
            qty, price = Decimal(event.qty), Decimal(event.price)
            # A scaled product of at least 10^31 certainly exceeds the bound;
            # nearer cases are computed exactly and checked after replay.
            exceeded = exceeded or (
                bool(qty and price)
                and qty.adjusted() + price.adjusted() + account.currency_exponent >= 31
            )
        if exceeded:
            return ReportReason(
                code="NUMERIC_RANGE_EXCEEDED",
                message=(
                    f"Event {id_label(event.event_id)} at seq {seq_label(event.seq)} "
                    "exceeds the supported magnitude 10^30 minor units"
                ),
            )
    return None


def _replay_range_reason(trace: Sequence[TraceStep]) -> ReportReason | None:
    """Reject computed notionals or cash magnitudes beyond the bound."""
    for step in trace:
        if (
            abs(step.cash_minor) > MAX_MINOR_MAGNITUDE
            or abs(step.fees_total_minor) > MAX_MINOR_MAGNITUDE
            or (step.fill is not None and step.fill.notional_minor is not None
                and abs(step.fill.notional_minor) > MAX_MINOR_MAGNITUDE)
        ):
            return ReportReason(
                code="NUMERIC_RANGE_EXCEEDED",
                message=(
                    f"Computed amount at seq {seq_label(step.seq)} "
                    "exceeds the supported magnitude 10^30 minor units"
                ),
            )
    return None


def _snapshot_evidence(stream: EventStream) -> SnapshotEvidence:
    """Qualify snapshot provenance (ADR-003, addendum FIX-P052-06).

    Independent external proof requires an engine_reported snapshot at or
    after the last financial event — the snapshot(s) relied on for
    coverage; an engine_reported snapshot that predates later financial
    activity does not prove the state that activity produced.
    engine_calculated and exporter_normalized values are derived. With no
    financial events, any engine_reported snapshot qualifies.
    covering_snapshot_present (FIX-P052-08) records whether any snapshot,
    whatever its source_kind, sits after the last financial event (with
    no financial events, any snapshot covers), so the UI/export warning
    can distinguish derived covering evidence from no covering snapshot.
    """
    events = stream.events if isinstance(getattr(stream, "events", None), list) else []
    last_financial = -1
    for index, event in enumerate(events):
        if isinstance(event, FINANCIAL_TYPES):
            last_financial = index
    kinds: list[str] = []
    covering_reported = False
    covering_snapshot_present = False
    for index, event in enumerate(events):
        if not isinstance(event, AccountSnapshot):
            continue
        kind = getattr(event, "source_kind", None)
        if kind in _SNAPSHOT_KINDS and kind not in kinds:
            kinds.append(kind)
        if index > last_financial:
            covering_snapshot_present = True
            if kind == "engine_reported":
                covering_reported = True
    return SnapshotEvidence(
        source_kinds=kinds, independent_external_proof=covering_reported,
        covering_snapshot_present=covering_snapshot_present,
    )


def _snapshot_details(
    stream: EventStream, trace: Sequence[TraceStep],
) -> tuple[list[TraceSummaryRow], StateMismatch | None]:
    rows = []
    mismatch = None
    financial_ids: list[str] = []
    previous_positions = None
    expected_positions: dict[str, str] = {}
    prior_positions: dict[str, Decimal] = {
        instrument: Decimal(qty) for instrument, qty in stream.account.opening_positions.items()
    }
    for event, step in zip(stream.events, trace):
        if mismatch is None and isinstance(event, FINANCIAL_TYPES):
            financial_ids.append(event.event_id)
        if step.positions is not previous_positions:
            previous_positions = step.positions
            expected_positions = position_strings(step.positions)
        position_change = {}
        for instrument in sorted(set(step.positions) | set(prior_positions)):
            delta = _add_quantity(
                step.positions.get(instrument, Decimal(0)),
                prior_positions.get(instrument, Decimal(0)).copy_negate(),
            )
            if delta:
                position_change[instrument] = format(delta, "+f")
        prior_positions = step.positions
        detail: dict[str, object] = {"cash_delta_minor": step.cash_delta_minor, "position_change": position_change}
        if isinstance(event, OrderEvent):
            detail["order_id"] = event.order_id
        if isinstance(event, OrderAccepted):
            detail.update(order_side=event.side, order_instrument=event.instrument, order_qty=event.qty)
        elif isinstance(event, Fill):
            detail.update(
                fill_id=event.fill_id, fill_qty=event.qty, fill_price=event.price,
                fill_notional_minor=step.fill.notional_minor if step.fill is not None else None,
            )
        elif isinstance(event, Fee):
            detail.update(fee_id=event.fee_id, fill_id=event.fill_id, fee_amount_minor=event.amount_minor)
        observed = {}
        if isinstance(event, AccountSnapshot):
            observed = {
                "observed_cash_minor": event.cash_minor, "observed_positions": event.positions,
                "observed_fees_total_minor": event.fees_total_minor, "source_kind": event.source_kind,
            }
            if mismatch is None:
                differences = {}
                if event.cash_minor != step.cash_minor:
                    differences.update(
                        expected_cash_minor=step.cash_minor, observed_cash_minor=event.cash_minor,
                        delta_minor=event.cash_minor - step.cash_minor, currency=stream.account.currency,
                    )
                if not positions_match(step.positions, event.positions):
                    differences.update(expected_positions=expected_positions, observed_positions=event.positions)
                if event.fees_total_minor is not None and event.fees_total_minor != step.fees_total_minor:
                    differences.update(expected_fees_total_minor=step.fees_total_minor,
                                       observed_fees_total_minor=event.fees_total_minor)
                if differences:
                    mismatch = StateMismatch(
                        seq=event.seq, event_id=event.event_id, source_kind=event.source_kind,
                        causal_event_ids=financial_ids, **differences,
                    )
                else:
                    financial_ids.clear()
        rows.append(TraceSummaryRow(
            seq=event.seq, event_id=event.event_id, event_type=event.type,
            expected_cash_minor=step.cash_minor, expected_positions=expected_positions,
            expected_fees_total_minor=step.fees_total_minor, **observed, **detail,
        ))
    return rows, mismatch


def _sanitize_digest(value: object) -> str | None:
    """Accept only a well-formed SHA-256 hex digest; anything else is absent.

    A malformed caller-supplied digest must not make report
    construction raise (R2-01): it is treated as no digest, and the
    canonical digest is computed instead.
    """
    if isinstance(value, str) and len(value) == 64 and all(
        char in "0123456789abcdef" for char in value
    ):
        return value
    return None


def _fallback_report(digest: str | None, stream: object) -> AuditReport:
    """Minimal INVALID_INPUT report built only from literal-safe fields."""
    events = getattr(stream, "events", None)
    return AuditReport(
        schema="cashinvariant.report/v1", input_sha256=digest,
        event_count=len(events) if isinstance(events, list) else 0,
        status="INVALID_INPUT",
        reason=ReportReason(
            code="SCHEMA_VALIDATION_ERROR",
            message="Stream could not be structurally validated",
        ),
        invariant_results=unavailable_results(), trace_summary=[],
        snapshot_evidence=SnapshotEvidence(source_kinds=[], independent_external_proof=False),
    )


def validate_stream(stream: EventStream, input_sha256: str | None = None) -> AuditReport:
    """Return a deterministic audit of a normalized event stream.

    Total for any constructible stream, including streams assembled
    with ``model_construct`` and missing fields: the canonical digest
    is computed over a bounded projection, structural
    (``SCHEMA_VALIDATION_ERROR``) and numeric
    (``NUMERIC_RANGE_EXCEEDED``) bounds checks run before identity
    checks and replay, and a final safety net converts any residual
    unexpected failure into a structured INVALID_INPUT report instead
    of raising (R2-01). A malformed ``input_sha256`` argument is
    treated as absent rather than propagated into report
    construction.
    """
    digest = _sanitize_digest(input_sha256)
    if digest is None:
        try:
            digest = _sanitize_digest(getattr(stream, "input_sha256", None))
        except Exception:
            digest = None
    if digest is None:
        digest = _canonical_digest(stream)
    try:
        return _validate_stream(stream, digest)
    except Exception:
        return _fallback_report(digest, stream)


def _validate_stream(stream: EventStream, digest: str | None) -> AuditReport:
    events = getattr(stream, "events", None)
    report_fields = {
        "schema": "cashinvariant.report/v1", "input_sha256": digest,
        "event_count": len(events) if isinstance(events, list) else 0,
    }

    def invalid(reason: ReportReason, violation=None) -> AuditReport:
        return AuditReport(
            **report_fields, status="INVALID_INPUT", reason=reason, first_violation=violation,
            invariant_results=unavailable_results(violation), trace_summary=[],
            snapshot_evidence=_snapshot_evidence(stream),
        )

    structural = structural_reason(stream)
    if structural is not None:
        return invalid(structural)
    numeric_reason = _numeric_range_reason(stream)
    if numeric_reason is not None:
        return invalid(numeric_reason)
    identity = identity_error(stream)
    if identity is not None:
        violation, reason = identity
        return invalid(reason, violation)

    if stream.account.opening_cash_minor < 0 or any(
        Decimal(qty) < 0 for qty in stream.account.opening_positions.values()
    ):
        return invalid(ReportReason(
            code="SCHEMA_VALIDATION_ERROR", message="Negative opening cash or position",
        ))

    ledger = replay(stream)
    trace = ledger.trace
    replay_reason = _replay_range_reason(trace)
    if replay_reason is not None:
        return invalid(replay_reason)
    reason = None
    audited_stream = stream
    safe_trace = trace
    for index, (event, step) in enumerate(zip(stream.events, trace, strict=True)):
        if isinstance(event, Fill) and step.fill.notional_minor is None:
            reason = ReportReason(
                code="SCHEMA_VALIDATION_ERROR",
                message=(
                    f"Fill {id_label(event.event_id)} at seq {seq_label(event.seq)} "
                    "has no accepted order terms"
                ),
            )
            audited_stream = stream.model_copy(update={"events": stream.events[:index + 1]})
            trace = trace[:index + 1]
            safe_trace = trace[:-1]
            break

    evaluation = _evaluate_invariants(audited_stream, trace)
    results = evaluation.results
    first_violation = min(
        (item.first_violation for item in results if item.first_violation is not None),
        key=lambda item: (item.seq, item.invariant_id), default=None,
    )
    rows, mismatch = _snapshot_details(stream, safe_trace)
    totals = None
    if reason is not None:
        status = "INVALID_INPUT"
        results = [
            item if item.status == "FAIL" or item.invariant_id == "INV-01"
            else InvariantResult(item.invariant_id, "NOT_EVALUATED")
            for item in results
        ]
    else:
        state = ledger.state
        totals = AuditTotals(
            cash_minor=state.cash_minor, positions=position_strings(state.positions),
            fees_total_minor=state.fees_total_minor,
        )
        if first_violation is not None:
            status = "FAIL"
        elif evaluation.coverage_reason is not None:
            status, reason = "INCOMPLETE", evaluation.coverage_reason
        else:
            status = "PASS"
    return AuditReport(
        **report_fields, status=status, reason=reason, first_violation=first_violation,
        first_state_mismatch=mismatch, invariant_results=results, trace_summary=rows, totals=totals,
        snapshot_evidence=_snapshot_evidence(stream),
    )
````

## `src/cashinvariant/export.py`

````
"""Render an audit as a standalone, offline HTML document."""

from html import escape
import json

from plotly.graph_objects import Figure

from cashinvariant.report import AuditReport
from cashinvariant.schema import EventStream
from cashinvariant.ui.charts import cash_figure, positions_figure
from cashinvariant.ui.components import (
    MISSING, TIMELINE_COLUMNS, evidence_warning, invariant_rows, kpis, status_color, timeline_rows,
)


CSS = """
* { box-sizing: border-box }
body { margin: 0 auto; padding: 2rem; max-width: 76rem; color: #172438;
       background: #fff; font: 16px/1.5 system-ui, sans-serif }
h1, h2, h3 { line-height: 1.2 }
.status { color: white; padding: .5rem 1rem; border-radius: .4rem }
.warning { padding: .75rem; border-radius: .4rem; background: #fdf3e3; border: 1px solid #915500 }
.kpis, .witnesses, .charts { display: grid; gap: 1rem;
                            grid-template-columns: repeat(auto-fit, minmax(min(15rem, 100%), 1fr)) }
.kpis { grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)) }
.kpis div, pre { padding: .75rem; border-radius: .4rem; background: #eef3f8 }
dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums }
table { border-collapse: collapse; width: 100%; margin-bottom: 1.5rem }
th, td { text-align: left; padding: .45rem .65rem; border-bottom: 1px solid #cad4df }
thead, tbody tr:nth-child(even) { background: #eef3f8 }
figure { margin: 0; min-width: 0 }
svg { width: 100%; height: auto; font: 12px system-ui, sans-serif }
ul { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: .25rem 1rem }
pre { white-space: pre-wrap; overflow-wrap: anywhere }
code { overflow-wrap: anywhere }
"""


def _table(columns, rows) -> str:
    headings = "".join(f'<th scope="col">{escape(name)}</th>' for name in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(row[column]))}</td>" for column in columns) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table>"


def _static_chart(title: str, figure: Figure) -> str:
    """Render the traces as SVG without bundling the Plotly JavaScript runtime."""
    series = [
        (trace, [(x, y) for x, y in zip(trace.x, trace.y, strict=True) if y is not None])
        for trace in figure.data
    ]
    points = [point for _, values in series for point in values]
    if not points:
        return f"<figure><h3>{title}</h3><p>No trace data available.</p></figure>"
    xs, ys = zip(*points, strict=True)
    markers = [shape.x0 for shape in figure.layout.shapes]
    x_start, x_end = min((*xs, *markers)), max((*xs, *markers))
    y_start, y_end = min(ys), max(ys)

    def plot_x(seq):
        return 75 + 440 * ((seq - x_start) / (x_end - x_start) if x_start != x_end else .5)

    def plot_y(value):
        return 190 - 155 * float((value - y_start) / (y_end - y_start) if y_start != y_end else .5)

    marks = [
        f'<path d="M{plot_x(seq):.2f} 35V190" stroke="#b42318" stroke-dasharray="3 4"/>'
        for seq in markers
    ]
    legend = []
    for trace, values in series:
        color = trace.line.color or trace.marker.color
        legend.append(f'<li><span style="color:{color}">●</span> {trace.name}</li>')
        if not values:
            continue
        if len(values) == 1:
            seq, value = values[0]
            marks.append(f'<circle cx="{plot_x(seq):.2f}" cy="{plot_y(value):.2f}" r="4" fill="{color}"/>')
            continue
        coords = " ".join(f"{plot_x(x):.2f},{plot_y(y):.2f}" for x, y in values)
        dash = ' stroke-dasharray="7 4"' if trace.line.dash == "dash" else ""
        marks.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="2" fill="none"{dash}/>')

    x_ticks = (x_start,) if x_start == x_end else (x_start, x_end)
    y_ticks = (y_start,) if y_start == y_end else (y_start, y_end)
    labels = [
        f'<text x="{plot_x(x):.2f}" y="207" text-anchor="middle">{x}</text>' for x in x_ticks
    ] + [
        f'<text x="70" y="{plot_y(y) + 4:.2f}" text-anchor="end">{y}</text>' for y in y_ticks
    ]
    return f"""<figure><h3>{title}</h3>
<svg viewBox="0 0 540 245" role="img" aria-label="{title}">
<text x="75" y="22">{figure.layout.yaxis.title.text}</text>
<path d="M75 35V190H515" stroke="#8292a6" fill="none"/>
{"".join(marks)}{"".join(labels)}
<text x="295" y="235" text-anchor="middle">Event seq</text>
</svg><ul>{"".join(legend)}</ul></figure>"""


def _witness(title, witness) -> str:
    content = "<p>None recorded.</p>"
    if witness is not None:
        data = json.dumps(witness.model_dump(exclude_none=True), indent=2, ensure_ascii=False)
        content = f"<pre>{escape(data)}</pre>"
    return f"<section><h3>{title}</h3>{content}</section>"


def render_html(report: AuditReport, stream_meta: EventStream | None) -> str:
    """Render the audit with optional source metadata and raw witness events."""
    account = stream_meta.account if stream_meta is not None else None
    metrics = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>"
        for label, value in kpis(report, stream_meta).items()
    )
    invariants = invariant_rows(report)
    reason = ""
    if report.reason is not None:
        reason = f"<p>{escape(report.reason.code)} · {escape(report.reason.message)}</p>"
    warning_text = evidence_warning(report)
    warning = f'<p class="warning">{escape(warning_text)}</p>' if warning_text is not None else ""
    related_ids = set()
    if report.first_violation is not None:
        related_ids.update(report.first_violation.related_event_ids)
        related_ids.add(report.first_violation.event_id)
    if report.first_state_mismatch is not None:
        related_ids.update(report.first_state_mismatch.causal_event_ids)
        related_ids.add(report.first_state_mismatch.event_id)
    related = ""
    if related_ids and stream_meta is not None:
        events = [event.model_dump() for event in stream_meta.events if event.event_id in related_ids]
        related = (
            "<details><summary>Causal and related events</summary>"
            f"<pre>{escape(json.dumps(events, indent=2, ensure_ascii=False))}</pre></details>"
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>CashInvariant audit report</title>
<style>{CSS}</style>
</head>
<body>
<h1>CashInvariant audit report</h1>
<h2 class="status" style="background:{status_color(report.status)}">{report.status}</h2>
{reason}
{warning}
<p>Input SHA-256 <code>{escape(report.input_sha256 or MISSING)}</code></p>
<dl class="kpis">{metrics}</dl>
<h2>First-violation details</h2>
<div class="witnesses">
{_witness("First violation", report.first_violation)}
{_witness("First state mismatch", report.first_state_mismatch)}
</div>
{related}
<h2>Cash and positions</h2>
<div class="charts">
{_static_chart("Cash", cash_figure(report))}
{_static_chart("Positions", positions_figure(report))}
</div>
<h2>Invariant matrix</h2>
{_table(invariants[0], invariants)}
<h2>Event timeline</h2>
{_table(TIMELINE_COLUMNS, timeline_rows(report, account))}
</body>
</html>
"""
````

## `src/cashinvariant/fixtures/CI-A-valid-buy.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-A",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "2",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "3.00",
      "qty": "2",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 9783,
      "event_id": "e3",
      "positions": {
        "ABC": "2"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-B-partial-fills.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-B",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "3",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "2.00",
      "qty": "1",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 10183,
      "event_id": "e3",
      "positions": {
        "ABC": "1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "event_id": "e4",
      "fill_id": "f2",
      "order_id": "o1",
      "price": "2.50",
      "qty": "2",
      "seq": 4,
      "type": "FILL"
    },
    {
      "cash_minor": 9683,
      "event_id": "e5",
      "positions": {
        "ABC": "3"
      },
      "seq": 5,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-C-buy-then-sell.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-C",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "2",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "3.00",
      "qty": "2",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 9783,
      "event_id": "e3",
      "positions": {
        "ABC": "2"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "event_id": "e4",
      "instrument": "ABC",
      "order_id": "o2",
      "qty": "2",
      "seq": 4,
      "side": "SELL",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e5",
      "fill_id": "f2",
      "order_id": "o2",
      "price": "4.00",
      "qty": "2",
      "seq": 5,
      "type": "FILL"
    },
    {
      "cash_minor": 10583,
      "event_id": "e6",
      "positions": {},
      "seq": 6,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-D-deposit-withdraw.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-D",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "adjustment_id": "a1",
      "amount_minor": 500,
      "event_id": "e1",
      "kind": "DEPOSIT",
      "seq": 1,
      "type": "CASH_ADJUSTMENT"
    },
    {
      "cash_minor": 10883,
      "event_id": "e2",
      "positions": {},
      "seq": 2,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "adjustment_id": "a2",
      "amount_minor": -200,
      "event_id": "e3",
      "kind": "WITHDRAWAL",
      "seq": 3,
      "type": "CASH_ADJUSTMENT"
    },
    {
      "cash_minor": 10683,
      "event_id": "e4",
      "positions": {},
      "seq": 4,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-E-rejected-order.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-E",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "order_id": "o1",
      "seq": 1,
      "type": "ORDER_REJECTED"
    },
    {
      "cash_minor": 10383,
      "event_id": "e2",
      "positions": {},
      "seq": 2,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-F-partial-then-cancel.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-F",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "3",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "2.00",
      "qty": "1",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 10183,
      "event_id": "e3",
      "positions": {
        "ABC": "1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "event_id": "e4",
      "order_id": "o1",
      "seq": 4,
      "type": "ORDER_CANCELLED"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````
