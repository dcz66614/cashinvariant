# REVIEW_PACK_05 — P052 CashInvariant 1.0.2 (T018 freeze source, verbatim)

Generated for the T018 re-freeze. Every file below is reproduced
verbatim from the freeze tree; the SHA-256 column is authoritative
and matches `release/RELEASE_MANIFEST.json` in source-release.zip.
Coverage rule and exclusions: see `reviews/PACK_INDEX.md`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `tests/test_cli.py` | 2907 | `29df56c3d04d3b39c4945acc0c936484eb80d73b65eaa61fb97cb921793e3619` |
| `tests/test_diagnostics.py` | 6316 | `5a14d75db6658b2514e93334c72fd97f74fa448443b2e8197752829e0ece7920` |
| `tests/test_export.py` | 3885 | `50135e9d7d7ebb5cc7eddec77ecb4829507f4be89cdd1face3af3de99fcb8348` |
| `tests/test_fix_p052_08.py` | 5752 | `18754bf5890555931b4471452516951514af333d1e6a24f32eafa4baf693462b` |
| `tests/test_invariants.py` | 6075 | `fd6b8915fbbdab2f7dcd31b666a6e4b2ac04dcc62b868b4519d5703a59f76b85` |
| `tests/test_io.py` | 4740 | `27ad254187e477fca6c98c00d9f783a79382ea8d22fe329c94d33e2090b64f00` |
| `tests/test_ledger.py` | 3769 | `9be6d666911de1094036e413329978c7adc6c0b9285a435d6ccb011362b99409` |
| `tests/test_oracle_contract.py` | 7091 | `c4101da077a338152f3e6aa349019f440111510357198fd96c5e09d8af2d2b0a` |
| `tests/test_r1_fixes.py` | 7506 | `42d5e910d443aecd1b84cd65ca86a2b54fb51ad87ae9122a6c55c7ca7663a014` |
| `tests/test_r2_fixes.py` | 11852 | `5e6294a61643a329615589126ff799db69babad38f467f14aebedfc2179aa38e` |
| `tests/test_review_fixes.py` | 24937 | `28faa3eb5130450eaccce49fb4460d59c192925c2190a756c0e748bffc463e1f` |
| `tests/test_schema.py` | 7022 | `60a327244322470ec63c474b8a23bbc75112c72fe231ff116804514748d627a6` |

## `tests/test_cli.py`

````
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from jsonschema import Draft202012Validator
import pytest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples" / "fixtures"
REPORT_SCHEMA = Draft202012Validator(json.loads((ROOT / "schemas" / "report-v1.schema.json").read_bytes()))


def audit(source, destination):
    return subprocess.run(
        [sys.executable, "-m", "cashinvariant", "audit", str(source), "--report", str(destination)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(("fixture", "status", "exit_code", "reason"), [
    ("CI-A-valid-buy", "PASS", 0, None),
    ("CI-G-cash-update-dropped", "FAIL", 1, None),
    ("CI-M-duplicate-event-id", "INVALID_INPUT", 2, "DUPLICATE_EVENT_ID"),
    ("CI-L-missing-snapshot", "INCOMPLETE", 3, "SNAPSHOT_COVERAGE_GAP"),
])
def test_cli_exit_and_report(fixture, status, exit_code, reason, tmp_path):
    source = FIXTURES / f"{fixture}.json"
    destination = tmp_path / "out" / "report.json"

    result = audit(source, destination)
    assert result.returncode == exit_code, result.stderr
    raw_report = destination.read_bytes()
    report = json.loads(raw_report)
    REPORT_SCHEMA.validate(report)
    assert report["status"] == status
    assert report["input_sha256"] == sha256(source.read_bytes()).hexdigest()
    assert result.stdout.splitlines() == [f"{status} ({report['event_count']} events)"]
    assert (report.get("reason") or {}).get("code") == reason
    if status == "INVALID_INPUT":
        assert "Duplicate event ID" in result.stderr
    else:
        assert result.stderr == ""
        assert report["event_count"] == len(json.loads(source.read_bytes())["events"])
    if status == "FAIL":
        assert report["first_violation"]["event_id"] == "e4"
        assert report["first_state_mismatch"]["delta_minor"] == 22502250

    repeated = audit(source, destination)
    assert repeated.returncode == exit_code
    assert destination.read_bytes() == raw_report


def test_cli_missing_file(tmp_path):
    destination = tmp_path / "report.json"
    result = audit(tmp_path / "missing.json", destination)
    assert result.returncode == 2
    assert "missing.json" in result.stderr
    assert "Could not read input path" in result.stderr
    report = json.loads(destination.read_bytes())
    REPORT_SCHEMA.validate(report)
    assert result.stdout.splitlines() == ["INVALID_INPUT (0 events)"]
    assert report["status"] == "INVALID_INPUT"
    assert report["input_sha256"] is None
    assert report["reason"]["code"] == "INPUT_READ_ERROR"


def test_cli_cannot_write_report_to_directory(tmp_path):
    result = audit(FIXTURES / "CI-A-valid-buy.json", tmp_path)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "could not write report" in result.stderr
    assert tmp_path.is_dir()
````

## `tests/test_diagnostics.py`

````
from hashlib import sha256
import json

from jsonschema import Draft202012Validator
from pydantic import ValidationError
import pytest

from cashinvariant import AuditReport, validate_stream
from cashinvariant.io import load_stream
from cashinvariant.report import serialize_report
from cashinvariant.schema import EventStream
from test_ledger import event_stream
from test_oracle_contract import adjustment, fee, fill, order, snapshot
from test_schema import GOLDEN_EVENTS, GOLDEN_REPORT, published_schema


def test_5047_first_cash_breach_and_first_observed_mismatch():
    raw = json.dumps({**GOLDEN_EVENTS, "events": GOLDEN_EVENTS["events"][:5]}, indent=2).encode()
    report = validate_stream(load_stream(raw))
    assert isinstance(report, AuditReport)
    expected = {
        **GOLDEN_REPORT,
        "input_sha256": sha256(raw).hexdigest(),
        "first_state_mismatch": {**GOLDEN_REPORT["first_state_mismatch"], "source_kind": "engine_reported"},
    }
    assert json.loads(serialize_report(report)) == expected
    assert report.invariant_results[4].status == "PASS"
    assert report.trace_summary[3].observed_cash_minor is None
    assert report.trace_summary[4].expected_positions == {"ABC": "2500"}
    assert report.trace_summary[4].observed_cash_minor == 22500100
    assert report.totals.cash_minor == -2150


def test_late_position_mismatch_contains_only_financial_events_since_consistent_snapshot():
    source = event_stream([
        adjustment("before", 10, "DEPOSIT"), snapshot(1010, {}),
        order("o"), fill("f", "o", "1", "1"), fee("fee", "f", 5),
        {**snapshot(905, {}), "source_kind": "engine_calculated"}, snapshot(0, {}),
    ], policy="end_of_stream")
    report = validate_stream(source)
    assert report.status == "FAIL"
    assert report.first_violation.invariant_id == "INV-05"
    mismatch = report.first_state_mismatch
    assert (mismatch.seq, mismatch.causal_event_ids, mismatch.source_kind) == (6, ["e4", "e5"], "engine_calculated")
    assert (mismatch.expected_positions, mismatch.observed_positions) == ({"ABC": "1"}, {})
    assert mismatch.delta_minor is None
    assert report.trace_summary[-1].expected_cash_minor == 905


def test_optional_fee_observation_is_visible_in_snapshot_comparison():
    source = event_stream([
        order("o"), fill("f", "o", "1", "1"), fee("fee", "f", 10),
        {**snapshot(890, {"ABC": "1"}), "fees_total_minor": 9},
    ], policy="end_of_stream")
    report = validate_stream(source)
    # ADR-001 (review P1-3): a contradictory fee total is a FAIL, not a PASS.
    assert report.status == "FAIL"
    assert (report.first_violation.invariant_id, report.first_violation.code) == (
        "INV-08", "FEE_TOTAL_MISMATCH",
    )
    assert report.first_state_mismatch.expected_fees_total_minor == 10
    assert report.first_state_mismatch.observed_fees_total_minor == 9
    assert report.totals.fees_total_minor == 10


@pytest.mark.parametrize(("source", "status", "reason"), [
    (event_stream([snapshot(1000, {})]), "PASS", None),
    (event_stream([snapshot(1000, {})], complete=False), "INCOMPLETE", "STREAM_DECLARED_INCOMPLETE"),
    (event_stream([adjustment("a", 1, "DEPOSIT")]), "INCOMPLETE", "SNAPSHOT_COVERAGE_GAP"),
    (event_stream([adjustment("a", -1001, "WITHDRAWAL")], complete=False), "FAIL", None),
    (event_stream([fee("fee", "unknown", 1)]), "FAIL", None),
    (event_stream([order("o"), {"type": "ORDER_CANCELLED", "order_id": "o"},
                   fill("f", "o", "1", "1")]), "FAIL", None),
    (event_stream([snapshot(-1, {})], cash=-1), "INVALID_INPUT", "SCHEMA_VALIDATION_ERROR"),
])
def test_status_precedence_and_frozen_report_schema(source, status, reason):
    report = validate_stream(source)
    assert report.status == status
    assert (report.reason and report.reason.code) == reason
    if status == "INCOMPLETE":
        assert report.first_violation is None
    Draft202012Validator(published_schema("report")).validate(json.loads(serialize_report(report)))


@pytest.mark.parametrize(("change", "code"), [
    ({"event_id": "e1"}, "DUPLICATE_EVENT_ID"), ({"seq": 1}, "NON_INCREASING_SEQ"),
    ({"type": "MARK"}, "UNKNOWN_EVENT_TYPE"),
])
def test_programmatic_inv01_invalidates_input_before_replay(change, code):
    source = event_stream([adjustment("a", -1001, "WITHDRAWAL"), snapshot(0, {})])
    source.events[1] = source.events[1].model_copy(update=change)
    report = validate_stream(source)
    assert (report.status, report.reason.code, report.first_violation.invariant_id) == ("INVALID_INPUT", code, "INV-01")
    assert report.trace_summary == []
    assert report.totals is None


def test_unknown_fill_order_makes_subsequent_balances_unsafe():
    source = event_stream([snapshot(1000, {}), fill("f", "unknown", "1", "1"), snapshot(900, {"ABC": "1"})])
    report = validate_stream(source)
    assert report.status == "INVALID_INPUT"
    assert (report.first_violation.invariant_id, report.first_violation.seq) == ("INV-02", 2)
    assert report.first_state_mismatch is None
    assert [row.seq for row in report.trace_summary] == [1]
    assert report.totals is None


def test_raw_hash_override_and_canonical_programmatic_serialization():
    source = event_stream([snapshot(1000, {"Z": "2", "A": "1"})], positions={"A": "1", "Z": "2"})
    wire = source.model_dump()
    canonical = json.dumps(wire, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    raw = json.dumps(wire, indent=4).encode()
    assert validate_stream(load_stream(raw)).input_sha256 == sha256(raw).hexdigest()
    assert validate_stream(load_stream(raw), "a" * 64).input_sha256 == "a" * 64
    report = validate_stream(source)
    assert report.input_sha256 == sha256(canonical).hexdigest()
    assert serialize_report(report) == serialize_report(validate_stream(EventStream.model_validate_json(canonical)))
    assert serialize_report(report).startswith('{"event_count":1,"input_sha256":')


def test_serializer_validates_report_before_export():
    report = validate_stream(event_stream([snapshot(1000, {})]))
    with pytest.raises(ValidationError):
        serialize_report(report.model_copy(update={"status": "INVALID_INPUT"}))
    payload = json.loads(serialize_report(report.model_copy(update={"input_sha256": None})))
    assert payload["input_sha256"] is None
````

## `tests/test_export.py`

````
from decimal import Decimal
import hashlib
from pathlib import Path

import pytest
from plotly.graph_objects import Figure

from cashinvariant.cli import main
from cashinvariant.diagnostics import validate_stream
from cashinvariant.export import render_html
from cashinvariant.io import load_stream
from cashinvariant.ui.charts import cash_figure, positions_figure


CI_G = Path(__file__).resolve().parents[1] / "examples" / "fixtures" / "CI-G-cash-update-dropped.json"


def test_chart_traces_show_event_sequences_and_only_observed_snapshots():
    report = validate_stream(load_stream(CI_G))
    cash = cash_figure(report)
    positions = positions_figure(report)
    assert isinstance(cash, Figure)
    assert [trace.name for trace in cash.data] == ["Expected cash", "Observed cash", "First violation"]
    assert cash.data[0].x == (1, 2, 3, 4, 5)
    assert cash.data[0].y == (25000100, 22500100, 22500100, -2150, -2150)
    assert cash.data[1].x == (3, 5)
    assert cash.data[1].y == (22500100, 22500100)
    assert cash.data[2].x == (4,)
    assert cash.data[2].y == (-2150,)
    assert cash.layout.shapes[0].x0 == 4
    assert isinstance(positions, Figure)
    assert [trace.name for trace in positions.data] == ["ABC expected", "ABC observed"]
    assert positions.data[0].x == (1, 2, 3, 4, 5)
    assert positions.data[0].y == (0, 250, 250, 2500, 2500)
    assert positions.data[1].x == (3, 5)
    assert positions.data[1].y == (250, 2500)


def test_position_chart_distinguishes_an_omitted_position_from_an_omitted_snapshot():
    stream = load_stream(CI_G)
    first_snapshot = stream.events[2]
    first_snapshot.positions = {"OTHER": "1.125"}
    report = validate_stream(stream)
    traces = {trace.name: trace for trace in positions_figure(report).data}
    assert traces["ABC observed"].x == (3, 5)
    assert traces["ABC observed"].y == (0, 2500)
    assert traces["OTHER observed"].y == (Decimal("1.125"), 0)


def test_html_is_offline_and_contains_ci_g_evidence():
    stream = load_stream(CI_G)
    html = render_html(validate_stream(stream), stream)
    assert "http://" not in html
    assert "https://" not in html
    assert "<script" not in html
    assert "default-src 'none'" in html
    assert html.count("<svg") == 2
    assert ">FAIL</h2>" in html
    assert "First violation seq</dt><dd>4</dd>" in html
    assert "<td>USD -21.50</td><td>USD 225001.00</td><td>USD 225022.50</td>" in html
    assert "CASH_LIMIT_BREACH" in html
    assert "First state mismatch" in html
    assert "causal_event_ids" in html
    assert "INV-10" in html
    assert hashlib.sha256(CI_G.read_bytes()).hexdigest() in html


def test_html_escapes_raw_witnesses_and_instrument_labels():
    stream = load_stream(CI_G)
    stream.events[0].instrument = "<img src=x onerror=alert(1)>"
    html = render_html(validate_stream(stream), stream)
    assert "<img" not in html
    assert "&lt;img" in html


@pytest.mark.parametrize(("valid_input", "status", "code"), [
    (True, "FAIL", 1),
    (False, "INVALID_INPUT", 2),
])
def test_cli_writes_json_and_html(valid_input, status, code, tmp_path):
    bad_input = tmp_path / "invalid.json"
    bad_input.write_text("{}")
    path = CI_G if valid_input else bad_input
    report = tmp_path / "out" / "report.json"
    html = tmp_path / "out" / "report.html"
    assert main(["audit", str(path), "--report", str(report), "--html", str(html)]) == code
    assert f'"status":"{status}"' in report.read_text()
    html_text = html.read_text()
    assert f">{status}</h2>" in html_text
    assert hashlib.sha256(path.read_bytes()).hexdigest() in html_text


def test_cli_rejects_colliding_report_paths(tmp_path):
    report = tmp_path / "report"
    with pytest.raises(SystemExit) as error:
        main(["audit", str(CI_G), "--report", str(report), "--html", str(report)])
    assert error.value.code == 2
    assert not report.exists()
````

## `tests/test_fix_p052_08.py`

````
"""FIX-P052-08: packaged fixtures and covering-snapshot warning wording.

Final-review R1 non-blocking findings:
(a) non-editable installs could not collect the E2E tests because the
    UI derived the fixture directory from __file__; the 14 golden
    fixtures now ship as package data.
(b) evidence_warning described an opening-only snapshot as covering
    derived evidence; SnapshotEvidence.covering_snapshot_present now
    lets the warning distinguish the two cases.
"""

from importlib.resources import files
import json
from pathlib import Path

from jsonschema import Draft202012Validator
import pytest

from cashinvariant import validate_stream
from cashinvariant.report import serialize_report
from cashinvariant.schema import AuditReport as WireAuditReport
from cashinvariant.ui.components import evidence_warning
from test_ledger import event_stream
from test_oracle_contract import fill, order, snapshot
from test_schema import GOLDEN_REPORT, published_schema


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_FIXTURES = ROOT / "examples" / "fixtures"


# --- (a) packaged fixtures ---------------------------------------------------


def test_packaged_fixtures_match_examples_byte_for_byte():
    packaged = Path(str(files("cashinvariant") / "fixtures"))
    if not packaged.is_dir():
        pytest.skip(
            "packaged fixtures (cashinvariant/fixtures) are absent in this "
            "install; byte-for-byte comparison applies to a source checkout "
            "or a wheel built with the package data"
        )
    if not EXAMPLES_FIXTURES.is_dir():
        pytest.skip("examples/fixtures absent; not a source checkout")
    packaged_names = sorted(path.name for path in packaged.glob("*.json"))
    examples_names = sorted(path.name for path in EXAMPLES_FIXTURES.glob("*.json"))
    assert packaged_names == examples_names
    assert len(packaged_names) == 14
    for name in examples_names:
        assert (packaged / name).read_bytes() == (EXAMPLES_FIXTURES / name).read_bytes(), name


def test_fixture_dir_resolves_to_the_fourteen_golden_fixtures():
    from cashinvariant.ui.app import FIXTURE_DIR

    assert FIXTURE_DIR.is_dir()
    assert len(sorted(FIXTURE_DIR.glob("*.json"))) == 14


# --- (b) covering_snapshot_present and the three warning states --------------


def _assert_schema_valid(report):
    Draft202012Validator(published_schema("report")).validate(
        json.loads(serialize_report(report))
    )


def test_covering_independent_proof_has_no_warning():
    report = validate_stream(event_stream([
        order("o"), fill("f", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
    ]))
    assert report.status == "PASS"
    assert report.snapshot_evidence.covering_snapshot_present is True
    assert report.snapshot_evidence.independent_external_proof is True
    assert evidence_warning(report) is None
    _assert_schema_valid(report)


def test_covering_derived_snapshot_warns_as_derived_cover():
    report = validate_stream(event_stream([
        order("o"), fill("f", "o", "1", "1"),
        {**snapshot(900, {"ABC": "1"}), "source_kind": "engine_calculated"},
    ]))
    assert report.status == "PASS"
    assert report.snapshot_evidence.covering_snapshot_present is True
    assert report.snapshot_evidence.independent_external_proof is False
    assert evidence_warning(report) == (
        "Snapshot evidence covering the latest financial activity "
        "(engine_calculated) is derived and does not constitute "
        "independent external proof."
    )
    _assert_schema_valid(report)
    payload = json.loads(serialize_report(report))
    assert payload["snapshot_evidence"]["covering_snapshot_present"] is True


def test_opening_snapshot_only_warns_no_covering_snapshot():
    # Only an opening engine_reported snapshot; the fill after it is not
    # covered, so the warning must not call that snapshot covering.
    report = validate_stream(event_stream([
        snapshot(1000, {}), order("o"), fill("f", "o", "1", "1"),
    ]))
    assert report.snapshot_evidence.source_kinds == ["engine_reported"]
    assert report.snapshot_evidence.covering_snapshot_present is False
    assert report.snapshot_evidence.independent_external_proof is False
    assert evidence_warning(report) == (
        "No snapshot covers the latest financial activity. "
        "Snapshot evidence (engine_reported) does not constitute "
        "independent external proof."
    )
    _assert_schema_valid(report)


def test_no_snapshot_still_has_no_warning():
    report = validate_stream(event_stream([order("o"), fill("f", "o", "1", "1")]))
    assert report.snapshot_evidence.source_kinds == []
    assert report.snapshot_evidence.covering_snapshot_present is False
    assert evidence_warning(report) is None
    _assert_schema_valid(report)


def test_snapshot_without_financial_events_covers():
    report = validate_stream(event_stream([
        {**snapshot(1000, {}), "source_kind": "exporter_normalized"},
    ]))
    assert report.snapshot_evidence.covering_snapshot_present is True
    assert report.snapshot_evidence.independent_external_proof is False
    assert evidence_warning(report) == (
        "Snapshot evidence covering the latest financial activity "
        "(exporter_normalized) is derived and does not constitute "
        "independent external proof."
    )
    _assert_schema_valid(report)


def test_pre_fix_report_without_covering_field_still_reads():
    legacy = json.loads(json.dumps(GOLDEN_REPORT))
    del legacy["snapshot_evidence"]["covering_snapshot_present"]
    Draft202012Validator(published_schema("report")).validate(legacy)
    report = WireAuditReport.model_validate(legacy)
    assert report.snapshot_evidence.covering_snapshot_present is False
````

## `tests/test_invariants.py`

````
from dataclasses import replace

import pytest

from cashinvariant import invariants
from cashinvariant.ledger import replay
from test_ledger import event_stream
from test_oracle_contract import adjustment, fee, fill, order, snapshot


def check(source):
    return invariants.evaluate_invariants(source, replay(source).trace)


def result(source, invariant_id):
    return next(item for item in check(source).results if item.invariant_id == invariant_id)


def test_all_ten_invariants_pass_and_postings_balance():
    source = event_stream([
        order("buy"), fill("f1", "buy", "1", "2"), snapshot(800, {"ABC": "1"}),
        fee("charge", "f1", 20), snapshot(780, {"ABC": "1.0"}),
        fee("rebate", "f1", -5), snapshot(785, {"ABC": "1"}),
        order("sell", "SELL"), fill("f2", "sell", "1", "5"), snapshot(1285, {}),
        adjustment("a1", 100, "DEPOSIT"), snapshot(1385, {}),
        adjustment("a2", -50, "WITHDRAWAL"), snapshot(1335, {}),
    ])
    evaluation = check(source)
    assert [(item.invariant_id, item.status) for item in evaluation.results] == [
        (f"INV-{number:02d}", "PASS") for number in range(1, 11)
    ]
    assert [
        (entry.debit_account, entry.credit_account, entry.debit_minor, entry.credit_minor)
        for entry in evaluation.control_entries
    ] == [
        ("TRADE_CLEARING", "CASH", 200, 200), ("FEE_EXPENSE", "CASH", 20, 20),
        ("CASH", "FEE_EXPENSE", 5, 5), ("CASH", "TRADE_CLEARING", 500, 500),
        ("CASH", "EXTERNAL_FUNDING", 100, 100), ("EXTERNAL_FUNDING", "CASH", 50, 50),
    ]


@pytest.mark.parametrize("change", [{"event_id": "e1"}, {"seq": 1}, {"seq": 0}, {"type": "MARK"}])
def test_inv01_rejects_bad_event_identity_order_or_type(change):
    source = event_stream([order("o"), snapshot(1000, {})])
    source.events[1] = source.events[1].model_copy(update=change)
    violation = result(source, "INV-01").first_violation
    assert violation.code == "EVENT_IDENTITY_OR_ORDER"
    assert violation.seq == change.get("seq", 2)


@pytest.mark.parametrize("prior", [
    [], [{"type": "ORDER_REJECTED", "order_id": "o"}],
    [order("o"), {"type": "ORDER_CANCELLED", "order_id": "o"}],
    [order("o"), {"type": "ORDER_EXPIRED", "order_id": "o"}],
])
def test_inv02_rejects_unknown_unaccepted_and_terminated_orders(prior):
    source = event_stream([*prior, fill("f", "o", "1", "1")])
    assert result(source, "INV-02").first_violation.seq == len(prior) + 1


def test_inv03_cumulative_quantity_exceeds_acceptance():
    source = event_stream([order("o"), fill("f1", "o", "0.7", "1"), fill("f2", "o", "0.4", "1")])
    violation = result(source, "INV-03").first_violation
    assert (violation.seq, violation.expected_qty, violation.observed_qty) == (3, "1", "1.1")
    assert violation.related_event_ids == ["e1", "e2", "e3"]


def test_inv04_and_inv05_compare_observed_state_to_shadow_at_snapshot():
    source = event_stream([order("o"), fill("f", "o", "1", "1"), snapshot(1000, {})])
    evaluation = check(source)
    cash = evaluation.results[3].first_violation
    positions = evaluation.results[4].first_violation
    assert (cash.seq, cash.expected_cash_minor, cash.observed_cash_minor) == (3, 900, 1000)
    assert (positions.seq, positions.expected_positions, positions.observed_positions) == (3, {"ABC": "1"}, {})


@pytest.mark.parametrize("events", [
    [order("o"), fill("f", "o", "1", "10.01")],
    [order("o"), fill("f", "o", "1", "10"), fee("fee", "f", 1)],
    [adjustment("a", -1001, "WITHDRAWAL")],
])
def test_inv06_identifies_the_cash_changing_event(events):
    violation = result(event_stream(events), "INV-06").first_violation
    assert (violation.seq, violation.expected_cash_minor) == (len(events), -1)


def test_inv07_detects_overselling_even_when_cash_increases():
    source = event_stream([order("o", "SELL"), fill("f", "o", "1", "1")], positions={"ABC": "0.5"})
    violation = result(source, "INV-07").first_violation
    assert (violation.seq, violation.expected_positions) == (2, {"ABC": "-0.5"})
    assert result(source, "INV-06").status == "PASS"


@pytest.mark.parametrize("fees", [
    [fee("fee", "unknown", 10)],
    [fee("fee", "f", 10), fee("fee", "f", 5)],
    [{**fee("fee", "f", 10), "currency": "EUR"}],
])
def test_inv08_rejects_unlinked_duplicate_and_wrong_currency_fees(fees):
    source = event_stream([order("o"), fill("f", "o", "1", "1"), *fees])
    assert result(source, "INV-08").first_violation.seq == 2 + len(fees)


def test_inv09_checks_each_entry_even_if_their_imbalances_cancel(monkeypatch):
    source = event_stream([adjustment("a", 10, "DEPOSIT"), adjustment("b", 10, "DEPOSIT")])
    entries = invariants.control_entries(source, replay(source).trace)
    monkeypatch.setattr(invariants, "control_entries", lambda *_: [
        replace(entries[0], debit_minor=11), replace(entries[1], credit_minor=11),
    ])
    assert result(source, "INV-09").first_violation.seq == 1


@pytest.mark.parametrize(("events", "options", "code"), [
    ([adjustment("a", 0, "OTHER")], {}, "SNAPSHOT_COVERAGE_GAP"),
    ([adjustment("a", 1, "DEPOSIT"), adjustment("b", 1, "DEPOSIT"), snapshot(1002, {})],
     {}, "SNAPSHOT_COVERAGE_GAP"),
    ([snapshot(1000, {}), order("o")], {"policy": "end_of_stream"}, "SNAPSHOT_COVERAGE_GAP"),
    ([], {"policy": "none"}, "SNAPSHOT_COVERAGE_GAP"),
    ([snapshot(1000, {})], {"complete": False}, "STREAM_DECLARED_INCOMPLETE"),
])
def test_inv10_coverage_gap_or_partial_stream(events, options, code):
    evaluation = check(event_stream(events, **options))
    assert evaluation.coverage_reason.code == code
    coverage = evaluation.results[-1]
    assert (coverage.invariant_id, coverage.status, coverage.first_violation) == ("INV-10", "INCOMPLETE", None)


@pytest.mark.parametrize("policy", ["after_each_financial_event", "end_of_stream", "none"])
def test_inv10_allows_nonfinancial_events_between_financial_event_and_snapshot(policy):
    source = event_stream([adjustment("a", 1, "DEPOSIT"), order("o"), snapshot(1001, {})], policy=policy)
    assert result(source, "INV-10").status == "PASS"
````

## `tests/test_io.py`

````
"""Acceptance tests for raw local input and event integrity."""

import hashlib
import json

import pytest

from cashinvariant.io import MAX_EVENTS, MAX_INPUT_BYTES, InvalidInputError, load_stream


def make_stream(events=()):
    return {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": " synthetic ", "mode": "CASH_LONG_ONLY", "currency": "USD",
            "currency_exponent": 2, "rounding": "ROUND_HALF_EVEN",
            "opening_cash_minor": 500, "opening_positions": {"€": "0.000"},
        },
        "coverage": {"complete": False, "snapshot_policy": "none"},
        "events": list(events),
    }


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def rejected_order(seq, event_id):
    return {"seq": seq, "event_id": event_id, "type": "ORDER_REJECTED", "order_id": "o"}


def fill(**fields):
    return {
        "seq": 1, "event_id": "e1", "type": "FILL", "fill_id": "f",
        "order_id": "o", "qty": "1.00", "price": "0.05", **fields,
    }


@pytest.mark.parametrize("use_path", [False, True])
def test_load_preserves_values_and_hashes_raw_bytes(tmp_path, use_path):
    document = make_stream([fill(), rejected_order(8, " e1 ")])
    raw = b" \r\n" + encode(document) + b"\n"
    path = tmp_path / "events.json"
    path.write_bytes(raw)

    stream = load_stream(path if use_path else raw)

    assert stream.input_sha256 == hashlib.sha256(raw).hexdigest()
    assert stream.input_sha256 != load_stream(encode(document)).input_sha256
    assert stream.model_dump(exclude_unset=True) == document


@pytest.mark.parametrize(("raw", "code"), [
    (b"\xff", "INVALID_UTF8"),
    (b"\xef\xbb\xbf{}", "INVALID_JSON"),
    (b'{"schema":', "INVALID_JSON"),
    (b"{} {}", "INVALID_JSON"),
    (b"[" * 10_000 + b"]" * 10_000, "INVALID_JSON"),
    (b'{"a":{"x":1,"x":2}}', "DUPLICATE_JSON_KEY"),
    (b'{"a":' + b"9" * 5000 + b"}", "INVALID_NUMBER"),
    (b'{"a":NaN}', "INVALID_NUMBER"),
    (b'{"a":Infinity}', "INVALID_NUMBER"),
    (b'{"a":-Infinity}', "INVALID_NUMBER"),
    (b"[]", "SCHEMA_VALIDATION_ERROR"),
    (encode(make_stream([fill(price=2.0)])), "INVALID_NUMBER"),
    (encode(make_stream([fill(qty=2.0)])), "INVALID_NUMBER"),
    (encode(make_stream([fill(qty=" 1.0")])), "SCHEMA_VALIDATION_ERROR"),
    (encode(make_stream([fill(type="UNKNOWN")])), "UNKNOWN_EVENT_TYPE"),
    (encode(make_stream([rejected_order(1, "a"), rejected_order(3, "a")])), "DUPLICATE_EVENT_ID"),
    (encode(make_stream([rejected_order(3, "a"), rejected_order(3, "b")])), "NON_INCREASING_SEQ"),
    (encode(make_stream([rejected_order(3, "a"), rejected_order(1, "b")])), "NON_INCREASING_SEQ"),
])
def test_rejects_invalid_raw_input(raw, code):
    with pytest.raises(InvalidInputError) as failure:
        load_stream(raw)

    assert failure.value.status == "INVALID_INPUT"
    assert failure.value.code == code
    assert failure.value.input_sha256 == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("money_token", [b"500.0", b"5e2", b'"500"', b"true"])
def test_rejects_invalid_minor_unit_tokens(money_token):
    raw = encode(make_stream()).replace(b'"opening_cash_minor":500', b'"opening_cash_minor":' + money_token)

    with pytest.raises(InvalidInputError) as failure:
        load_stream(raw)

    assert failure.value.code == (
        "SCHEMA_VALIDATION_ERROR" if money_token in {b'"500"', b"true"} else "INVALID_NUMBER"
    )


@pytest.mark.parametrize("use_path", [False, True])
def test_byte_limit_accepts_boundary_and_rejects_larger_input(tmp_path, use_path):
    document = encode(make_stream())
    at_limit = document.ljust(MAX_INPUT_BYTES, b" ")
    path = tmp_path / "events.json"

    path.write_bytes(at_limit)
    assert load_stream(path if use_path else at_limit).events == []

    too_large = at_limit + b" "
    path.write_bytes(too_large)
    with pytest.raises(InvalidInputError) as failure:
        load_stream(path if use_path else too_large)
    assert failure.value.code == "INPUT_TOO_LARGE"


def test_event_limit_accepts_boundary_and_rejects_larger_input():
    events = [rejected_order(seq, f"e{seq}") for seq in range(MAX_EVENTS)]
    raw = encode(make_stream(events))
    assert len(load_stream(raw).events) == MAX_EVENTS

    events.append(rejected_order(MAX_EVENTS, "overflow"))
    with pytest.raises(InvalidInputError) as failure:
        load_stream(encode(make_stream(events)))

    assert failure.value.code == "TOO_MANY_EVENTS"


def test_reports_file_read_error(tmp_path):
    with pytest.raises(InvalidInputError) as failure:
        load_stream(tmp_path / "missing.json")

    assert failure.value.code == "INPUT_READ_ERROR"
    assert failure.value.input_sha256 is None
````

## `tests/test_ledger.py`

````
from decimal import Decimal, localcontext

import pytest

from cashinvariant.ledger import replay
from cashinvariant.schema import EventStream
from oracle.reference_ledger import replay as reference_replay
from test_oracle_contract import adjustment, fee, fill, order, snapshot, stream


def event_stream(events, *, complete=True, policy="after_each_financial_event", **account):
    wire = stream(events, **account)
    wire["coverage"] = {"complete": complete, "snapshot_policy": policy}
    return EventStream.model_validate(wire)


def test_partial_fills_cancel_delayed_fees_and_adjustments():
    source = event_stream([
        order("o", qty="2"),
        fill("f1", "o", "0.5", "2.00"),
        snapshot(-999, {"ABC": "999"}),
        fill("f2", "o", "0.25", "4.00"),
        {"type": "ORDER_CANCELLED", "order_id": "o"},
        fee("fee1", "f1", 25),
        fee("fee2", "f2", -5),
        adjustment("a1", 200, "DEPOSIT"),
        adjustment("a2", -30, "WITHDRAWAL"),
    ])
    result = replay(source)
    assert [(step.event_id, step.cash_minor, step.fees_total_minor) for step in result.trace] == [
        ("e1", 1000, 0), ("e2", 900, 0), ("e3", 900, 0), ("e4", 800, 0),
        ("e5", 800, 0), ("e6", 775, 25), ("e7", 780, 20), ("e8", 980, 20), ("e9", 950, 20),
    ]
    assert result.trace[2].positions == {"ABC": Decimal("0.5")}
    assert result.trace[4].order_before.status == "PARTIALLY_FILLED"
    cancelled = result.state.orders["o"]
    assert (cancelled.status, cancelled.remaining_qty) == ("CANCELLED", Decimal("1.25"))
    assert result.state.fills["f2"].notional_minor == 100
    oracle = reference_replay(source.model_dump())
    assert result.state.cash_minor == oracle.cash_minor
    assert result.state.positions == oracle.positions
    assert result.state.fees_total_minor == oracle.fees_total_minor
    assert cancelled.filled_qty == oracle.filled_qty_by_order["o"]


@pytest.mark.parametrize(("rounding", "cash"), [("ROUND_HALF_EVEN", 996), ("ROUND_HALF_UP", 994)])
def test_each_fill_is_rounded_before_summing(rounding, cash):
    result = replay(event_stream([
        order("o"), fill("f1", "o", "0.5", "0.05"), fill("f2", "o", "0.5", "0.05"),
    ], rounding=rounding))
    assert result.state.cash_minor == cash
    assert result.state.orders["o"].status == "FILLED"


def test_exact_arithmetic_and_sell_across_decimal_contexts():
    qty = "10000000000000000000000000000.01"
    source = event_stream([
        order("buy", qty=qty), fill("fb", "buy", qty, "1.5"),
        order("sell", "SELL", qty), fill("fs", "sell", qty, "1.5"),
    ], exponent=3, positions={"ABC": "0.00001"})
    with localcontext() as context:
        context.prec = 2
        result = replay(source)
    assert result.state.fills["fb"].notional_minor == 15000000000000000000000000000015
    assert result.trace[1].positions == {"ABC": Decimal(qty + "001")}
    assert result.state.positions == {"ABC": Decimal("0.00001")}
    assert result.state.cash_minor == 1000


def test_bad_order_references_remain_visible_as_replay_facts():
    result = replay(event_stream([
        fill("unknown", "missing", "1", "1"),
        {"type": "ORDER_REJECTED", "order_id": "rejected"},
        fill("rejected", "rejected", "1", "1"),
        order("o"), {"type": "ORDER_EXPIRED", "order_id": "o"},
        fill("expired", "o", "1", "1"),
    ]))
    assert result.trace[0].order_before is None
    assert result.trace[2].order_before.status == "REJECTED"
    assert result.trace[4].order_after.status == "EXPIRED"
    assert result.trace[5].order_before.status == "EXPIRED"
    assert result.state.fills["unknown"].notional_minor is None
    assert result.state.fills["rejected"].notional_minor is None
    assert result.state.fills["expired"].notional_minor == 100
````

## `tests/test_oracle_contract.py`

````
"""Hand-computed checks for the independent test ledger."""

import ast
from decimal import Decimal, ROUND_DOWN, localcontext
from pathlib import Path

import pytest

from oracle.reference_ledger import ReferenceState, replay


def order(order_id, side="BUY", qty="1", instrument="ABC"):
    return {
        "type": "ORDER_ACCEPTED", "order_id": order_id, "side": side,
        "instrument": instrument, "qty": qty,
    }


def fill(fill_id, order_id, qty, price):
    return {"type": "FILL", "fill_id": fill_id, "order_id": order_id, "qty": qty, "price": price}


def fee(fee_id, fill_id, amount_minor):
    return {
        "type": "FEE", "fee_id": fee_id, "fill_id": fill_id,
        "amount_minor": amount_minor, "currency": "USD",
    }


def adjustment(adjustment_id, amount_minor, kind):
    return {
        "type": "CASH_ADJUSTMENT", "adjustment_id": adjustment_id,
        "amount_minor": amount_minor, "kind": kind,
    }


def snapshot(cash_minor, positions):
    return {
        "type": "ACCOUNT_SNAPSHOT", "cash_minor": cash_minor,
        "positions": positions, "source_kind": "engine_reported",
    }


def stream(events, cash=1000, positions=None, rounding="ROUND_HALF_EVEN", exponent=2):
    return {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": "SYNTH-ORACLE", "mode": "CASH_LONG_ONLY", "currency": "USD",
            "currency_exponent": exponent, "rounding": rounding, "opening_cash_minor": cash,
            "opening_positions": {} if positions is None else positions,
        },
        "coverage": {"complete": True, "snapshot_policy": "after_each_financial_event"},
        "events": [
            {"seq": seq, "event_id": f"e{seq}", **event}
            for seq, event in enumerate(events, start=1)
        ],
    }


@pytest.mark.parametrize(("source", "expected"), [
    pytest.param(
        stream([order("o"), fill("f", "o", "1", "2.34"), snapshot(766, {"ABC": "1"})]),
        ReferenceState(766, {"ABC": Decimal("1")}, 0, {"o": Decimal("1")}),
        id="CI-A-buy-costs-234",
    ),
    pytest.param(
        stream([order("o"), fill("f1", "o", "0.5", "0.05"),
                fill("f2", "o", "0.5", "0.05")]),
        ReferenceState(996, {"ABC": Decimal("1")}, 0, {"o": Decimal("1")}),
        id="CI-B-half-even-two-2-minor-fills",
    ),
    pytest.param(
        stream([order("o"), fill("f1", "o", "0.5", "0.05"), fill("f2", "o", "0.5", "0.05")],
               rounding="ROUND_HALF_UP"),
        ReferenceState(994, {"ABC": Decimal("1")}, 0, {"o": Decimal("1")}),
        id="half-up-two-3-minor-fills",
    ),
    pytest.param(
        stream([order("buy"), fill("f1", "buy", "1", "2.00"),
                order("sell", "SELL"), fill("f2", "sell", "1", "2.50")]),
        ReferenceState(1050, {"ABC": Decimal("0")}, 0, {"buy": Decimal("1"), "sell": Decimal("1")}),
        id="CI-C-round-trip",
    ),
    pytest.param(
        stream([adjustment("a1", 500, "DEPOSIT"), adjustment("a2", -120, "WITHDRAWAL")]),
        ReferenceState(1380, {}, 0, {}),
        id="CI-D-net-external-funding-380",
    ),
    pytest.param(
        stream([{"type": "ORDER_REJECTED", "order_id": "o"}], positions={"XYZ": "2.50"}),
        ReferenceState(1000, {"XYZ": Decimal("2.50")}, 0, {}),
        id="CI-E-rejection-leaves-opening-balances",
    ),
    pytest.param(
        stream([order("o", qty="2"), fill("f", "o", "0.75", "2.00"),
                {"type": "ORDER_CANCELLED", "order_id": "o"}]),
        ReferenceState(850, {"ABC": Decimal("0.75")}, 0, {"o": Decimal("0.75")}),
        id="CI-F-cancel-preserves-fill",
    ),
    pytest.param(
        stream([order("o"), fill("f", "o", "1", "9.90"), fee("fee1", "f", 25)]),
        ReferenceState(-15, {"ABC": Decimal("1")}, 25, {"o": Decimal("1")}),
        id="CI-H-fee-overdraft",
    ),
    pytest.param(
        stream([order("o", qty="1"), fill("f1", "o", "0.6", "2.00"),
                fill("f2", "o", "0.6", "1.00")]),
        ReferenceState(820, {"ABC": Decimal("1.2")}, 0, {"o": Decimal("1.2")}),
        id="CI-I-cumulative-fill-exceeds-order",
    ),
    pytest.param(
        stream([order("o", "SELL", "1.5"), fill("f", "o", "1.5", "2.00")],
               positions={"ABC": "1.25", "XYZ": "7"}),
        ReferenceState(1300, {"ABC": Decimal("-0.25"), "XYZ": Decimal("7")}, 0,
                       {"o": Decimal("1.5")}),
        id="CI-J-oversell",
    ),
    pytest.param(
        stream([order("o"), fill("f", "o", "1", "2.00"), fee("fee1", "f", -7),
                order("exp", instrument="XYZ"), {"type": "ORDER_EXPIRED", "order_id": "exp"}]),
        ReferenceState(807, {"ABC": Decimal("1")}, -7, {"o": Decimal("1"), "exp": Decimal(0)}),
        id="rebate-and-unfilled-expiry",
    ),
    pytest.param(
        stream([order("o"), fill("f", "o", "1", "0.125")], exponent=3),
        ReferenceState(875, {"ABC": Decimal("1")}, 0, {"o": Decimal("1")}),
        id="three-digit-currency",
    ),
])
def test_hand_computed_balances(source, expected):
    assert replay(source) == expected


def test_ci_g_5047_second_fill_crosses_cash_limit_and_snapshot_has_no_effect():
    source = stream([
        order("o1", qty="2500"),
        fill("f1", "o1", "250", "100.00"),
        snapshot(22500100, {"ABC": "250"}),
        fill("f2", "o1", "2250", "100.01"),
        snapshot(22500100, {"ABC": "2500"}),
    ], cash=25000100)

    assert replay({**source, "events": source["events"][:3]}).cash_minor == 22500100
    before_final_snapshot = replay({**source, "events": source["events"][:4]})
    assert before_final_snapshot == ReferenceState(
        -2150, {"ABC": Decimal("2500")}, 0, {"o1": Decimal("2500")}
    )

    assert replay(source) == before_final_snapshot
    assert source["events"][-1]["cash_minor"] - before_final_snapshot.cash_minor == 22502250


def test_decimal_math_is_independent_of_ambient_context():
    source = stream([
        order("o", qty="10000000000000000000000000001"),
        fill("f1", "o", "10000000000000000000000000000", "0"),
        fill("f2", "o", "0.50000000000000000000000000001", "0.01"),
    ])
    exact_qty = Decimal("10000000000000000000000000000.50000000000000000000000000001")
    with localcontext(prec=2, rounding=ROUND_DOWN):
        assert replay(source) == ReferenceState(999, {"ABC": exact_qty}, 0, {"o": exact_qty})


@pytest.mark.parametrize("terminal", ["ORDER_REJECTED", "ORDER_CANCELLED", "ORDER_EXPIRED"])
def test_fill_after_terminal_order_cannot_be_recomputed(terminal):
    source = stream([order("o"), {"type": terminal, "order_id": "o"}, fill("f", "o", "1", "2.00")])
    with pytest.raises(KeyError, match="o"):
        replay(source)


def test_oracle_only_imports_standard_library():
    path = Path(__file__).with_name("oracle") / "reference_ledger.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
    assert all(isinstance(node, ast.ImportFrom) and node.level == 0 for node in imports)
    assert {node.module for node in imports} == {"dataclasses", "decimal"}
````

## `tests/test_r1_fixes.py`

````
"""Regression tests for final-review R1 findings R1-02 and R1-03 (FIX-P052-07).

R1-02: the programmatic API accepted field values the JSON contract
rejects (negative or exponent-form fill prices, zero quantities, a
MARGIN account mode). R1-03: sign-contradictory cash adjustments
(DEPOSIT -100, WITHDRAWAL +100) were applied as reverse adjustments
instead of being rejected (PROJECT_BOOK §7.4).

Every illegal variant below is asserted on both entries: the JSON
loader must refuse it, and the same value injected past model
validation via ``model_copy`` must make ``validate_stream`` return
INVALID_INPUT / SCHEMA_VALIDATION_ERROR (ADR-004).
"""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from cashinvariant import validate_stream
from cashinvariant.cli import main
from cashinvariant.io import InvalidInputError, load_stream
from test_ledger import event_stream
from test_oracle_contract import adjustment, fill, order, snapshot

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples" / "fixtures"
CI_A = "CI-A-valid-buy.json"
CI_D = "CI-D-deposit-withdraw.json"


def fixture_document(name: str) -> dict:
    return json.loads((FIXTURES / name).read_bytes())


def set_path(document: dict, path: tuple, value) -> None:
    target = document
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value


def copy_event(index: int, **update):
    def inject(stream):
        stream.events[index] = stream.events[index].model_copy(update=update)
        return stream
    return inject


def copy_account(**update):
    def inject(stream):
        stream.account = stream.account.model_copy(update=update)
        return stream
    return inject


def copy_stream(**update):
    return lambda stream: stream.model_copy(update=update)


# (fixture, JSON path, JSON value, programmatic injection)
ILLEGAL_VARIANTS = [
    # R1-02 reproductions on CI-A (events: 0 order, 1 fill, 2 snapshot).
    pytest.param(CI_A, ("events", 1, "price"), "-1", copy_event(1, price="-1"), id="fill-price-negative"),
    pytest.param(CI_A, ("events", 1, "price"), "1E2", copy_event(1, price="1E2"), id="fill-price-exponent"),
    pytest.param(CI_A, ("events", 1, "price"), "-0.5", copy_event(1, price="-0.5"), id="fill-price-negative-fraction"),
    pytest.param(CI_A, ("events", 1, "qty"), "0", copy_event(1, qty="0"), id="fill-qty-zero"),
    pytest.param(CI_A, ("events", 1, "qty"), "-3", copy_event(1, qty="-3"), id="fill-qty-negative"),
    pytest.param(CI_A, ("events", 1, "qty"), "1E1", copy_event(1, qty="1E1"), id="fill-qty-exponent"),
    pytest.param(CI_A, ("events", 0, "qty"), "0", copy_event(0, qty="0"), id="order-qty-zero"),
    pytest.param(CI_A, ("account", "mode"), "MARGIN", copy_account(mode="MARGIN"), id="account-mode-margin"),
    pytest.param(CI_A, ("account", "currency_exponent"), 19, copy_account(currency_exponent=19), id="exponent-19"),
    pytest.param(CI_A, ("account", "currency_exponent"), -1, copy_account(currency_exponent=-1), id="exponent-negative"),
    pytest.param(
        CI_A, ("schema",), "cashinvariant.events/v2",
        copy_stream(schema_version="cashinvariant.events/v2"), id="schema-v2",
    ),
    # R1-03 reproductions on CI-D (events: 0 DEPOSIT +500, 2 WITHDRAWAL -200).
    pytest.param(CI_D, ("events", 0, "amount_minor"), -100, copy_event(0, amount_minor=-100), id="deposit-negative"),
    pytest.param(CI_D, ("events", 0, "amount_minor"), 0, copy_event(0, amount_minor=0), id="deposit-zero"),
    pytest.param(CI_D, ("events", 2, "amount_minor"), 100, copy_event(2, amount_minor=100), id="withdrawal-positive"),
    pytest.param(CI_D, ("events", 2, "amount_minor"), 0, copy_event(2, amount_minor=0), id="withdrawal-zero"),
    pytest.param(CI_D, ("events", 0, "kind"), "WIRE", copy_event(0, kind="WIRE"), id="adjustment-kind-unknown"),
]


@pytest.mark.parametrize(("fixture", "path", "value", "inject"), ILLEGAL_VARIANTS)
def test_illegal_variant_rejected_by_json_loader(fixture, path, value, inject):
    document = fixture_document(fixture)
    set_path(document, path, value)
    with pytest.raises(InvalidInputError) as error:
        load_stream(json.dumps(document).encode())
    assert error.value.code == "SCHEMA_VALIDATION_ERROR"


@pytest.mark.parametrize(("fixture", "path", "value", "inject"), ILLEGAL_VARIANTS)
def test_illegal_variant_rejected_by_programmatic_entry(fixture, path, value, inject):
    stream = inject(load_stream(FIXTURES / fixture))
    report = validate_stream(stream)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "SCHEMA_VALIDATION_ERROR")
    assert report.trace_summary == []


def test_sign_contradictory_deposit_rejected_by_cli(tmp_path):
    """R1-03 CLI reproduction: DEPOSIT -100 previously returned PASS."""
    document = fixture_document(CI_D)
    document["events"][0]["amount_minor"] = -100
    source = tmp_path / "deposit-negative.json"
    source.write_text(json.dumps(document))
    report_path = tmp_path / "report.json"
    assert main(["audit", str(source), "--report", str(report_path)]) == 2
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "INVALID_INPUT"
    assert payload["reason"]["code"] == "SCHEMA_VALIDATION_ERROR"


# --- Published JSON Schema carries the kind/sign constraint -----------------

def published_events_validator() -> Draft202012Validator:
    schema = json.loads((ROOT / "schemas" / "events-v1.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


@pytest.mark.parametrize(("index", "amount"), [(0, -100), (0, 0), (2, 100), (2, 0)])
def test_published_schema_rejects_sign_contradictory_adjustment(index, amount):
    document = fixture_document(CI_D)
    document["events"][index]["amount_minor"] = amount
    assert not published_events_validator().is_valid(document)


@pytest.mark.parametrize("amount", [-100, 0, 100])
def test_published_schema_accepts_other_with_any_sign(amount):
    document = fixture_document(CI_D)
    document["events"][0]["kind"] = "OTHER"
    document["events"][0]["amount_minor"] = amount
    assert published_events_validator().is_valid(document)


# --- Positive controls: contract-legal streams still pass ---------------------

def test_ci_a_and_ci_d_still_pass():
    for fixture in (CI_A, CI_D):
        assert validate_stream(load_stream(FIXTURES / fixture)).status == "PASS"


@pytest.mark.parametrize(("kind", "amount", "cash"), [
    ("DEPOSIT", 100, 1100),
    ("WITHDRAWAL", -100, 900),
    ("OTHER", -100, 900),
    ("OTHER", 100, 1100),
    ("OTHER", 0, 1000),
])
def test_sign_consistent_adjustments_pass(kind, amount, cash):
    source = event_stream([adjustment("a1", amount, kind), snapshot(cash, {})])
    assert validate_stream(source).status == "PASS"


def test_other_negative_amount_passes_through_json_loader():
    document = fixture_document(CI_D)
    document["events"][0]["kind"] = "OTHER"
    document["events"][0]["amount_minor"] = -100
    document["events"][1]["cash_minor"] = 10283
    document["events"][3]["cash_minor"] = 10083
    stream = load_stream(json.dumps(document).encode())
    assert validate_stream(stream).status == "PASS"


def test_zero_price_and_fractional_quantity_still_pass():
    # PriceString allows "0"; QuantityString allows fractions above zero.
    source = event_stream([
        order("o"), fill("f1", "o", "0.5", "0.00"), snapshot(1000, {"ABC": "0.5"}),
    ])
    assert validate_stream(source).status == "PASS"
````

## `tests/test_r2_fixes.py`

````
"""Regression tests for final-review R2 findings (FIX-P052-09).

R2-01: the programmatic entry still raised instead of returning a
report for streams assembled with ``model_construct`` and missing
fields (no ``events``, an event without ``kind``, a header without
``currency_exponent``), and a malformed ``input_sha256`` argument
made report construction raise ValidationError. Amendment 1.0.1
item 3 / ADR-003 promise a structured report for any constructible
``EventStream``; these tests pin that totality, including date-like
strings injected into typed fields with and without a snapshot.

R1-04 residual (reason-code mapping): Amendment item 4 promised
``NUMERIC_RANGE_EXCEEDED`` for every out-of-domain numeric input.
The verified mapping, pinned here on both entries, is: schema-domain
violations (``currency_exponent`` outside 0..18, type/pattern/enum
violations) take ``SCHEMA_VALIDATION_ERROR``; magnitude bounds on
schema-valid values (amounts, sequences, notionals and computed
totals beyond 10^30 minor units) take ``NUMERIC_RANGE_EXCEEDED``.
The boundary is inclusive: exactly 10^30 is legal and evaluated.
"""

import json
from pathlib import Path

import pytest

from cashinvariant import validate_stream
from cashinvariant.io import InvalidInputError, load_stream
from cashinvariant.report import serialize_report
from cashinvariant.schema import (
    AccountHeader, AccountSnapshot, CashAdjustment, Coverage, EventStream,
    Fill, OrderAccepted,
)

ROOT = Path(__file__).resolve().parents[1]
CI_A = ROOT / "examples" / "fixtures" / "CI-A-valid-buy.json"
BOUND = 10**30


def fresh_stream() -> EventStream:
    return load_stream(CI_A.read_bytes())


def assert_invalid(report, code: str) -> None:
    assert report.status == "INVALID_INPUT"
    assert report.reason is not None
    assert report.reason.code == code
    # The report must serialize: a returned report that cannot be
    # written is a no-report failure by another name.
    json.loads(serialize_report(report))


def with_events(stream: EventStream, events: list) -> EventStream:
    return stream.model_copy(update={"events": events})


# ---------------------------------------------------------------------------
# R2-01: model_construct totality
# ---------------------------------------------------------------------------

def test_stream_missing_events_returns_report():
    base = fresh_stream()
    stream = EventStream.model_construct(
        schema_version="cashinvariant.events/v1",
        account=base.account, coverage=base.coverage,
    )
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_stream_missing_account_returns_report():
    stream = EventStream.model_construct(
        schema_version="cashinvariant.events/v1",
        coverage=Coverage(complete=True, snapshot_policy="none"), events=[],
    )
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_adjustment_missing_kind_returns_report():
    stream = with_events(fresh_stream(), [CashAdjustment.model_construct(
        type="CASH_ADJUSTMENT", seq=1, event_id="e1",
        adjustment_id="a1", amount_minor=100,
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_header_missing_currency_exponent_returns_report():
    stream = fresh_stream().model_copy(update={"account": AccountHeader.model_construct(
        account_id="a", mode="CASH_LONG_ONLY", currency="USD",
        rounding="ROUND_HALF_EVEN", opening_cash_minor=0, opening_positions={},
    )})
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_snapshot_missing_source_kind_returns_report():
    stream = with_events(fresh_stream(), [AccountSnapshot.model_construct(
        type="ACCOUNT_SNAPSHOT", seq=1, event_id="e1", cash_minor=0, positions={},
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_event_missing_event_id_returns_report():
    stream = with_events(fresh_stream(), [Fill.model_construct(
        type="FILL", seq=1, order_id="o1", fill_id="f1", qty="1", price="1",
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_event_missing_seq_returns_report():
    stream = with_events(fresh_stream(), [Fill.model_construct(
        type="FILL", event_id="e1", order_id="o1", fill_id="f1", qty="1", price="1",
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_malformed_input_sha256_argument_does_not_raise():
    report = validate_stream(fresh_stream(), input_sha256="not-a-hash")
    assert report.status == "PASS"
    assert report.input_sha256 is not None and len(report.input_sha256) == 64
    json.loads(serialize_report(report))


def test_non_stream_inputs_return_reports():
    for bad in (None, 42, "stream", {"events": []}):
        assert_invalid(validate_stream(bad), "SCHEMA_VALIDATION_ERROR")


# ---------------------------------------------------------------------------
# R2-01: date-like strings in typed fields, with and without a snapshot
# ---------------------------------------------------------------------------

DATE = "2026-13-45"  # not a legal date, and not a legal value for any typed field below


def order_with(**update):
    fields = {
        "type": "ORDER_ACCEPTED", "seq": 1, "event_id": "e1", "order_id": "o1",
        "side": "BUY", "instrument": "XYZ", "qty": "10",
    }
    fields.update(update)
    return OrderAccepted.model_construct(**fields)


def snapshot_event(seq: int = 9):
    return AccountSnapshot.model_construct(
        type="ACCOUNT_SNAPSHOT", seq=seq, event_id="snap", cash_minor=100000,
        positions={}, source_kind="engine_reported",
    )


@pytest.mark.parametrize("with_snapshot", [False, True], ids=["no-snapshot", "with-snapshot"])
@pytest.mark.parametrize("update", [
    {"seq": DATE},
    {"qty": DATE},
    {"side": DATE},
], ids=["seq", "qty", "side"])
def test_date_string_in_order_fields_returns_report(update, with_snapshot):
    events = [order_with(**update)]
    if with_snapshot:
        events.append(snapshot_event())
    assert_invalid(validate_stream(with_events(fresh_stream(), events)), "SCHEMA_VALIDATION_ERROR")


@pytest.mark.parametrize("with_snapshot", [False, True], ids=["no-snapshot", "with-snapshot"])
def test_date_string_event_type_is_unknown_event_type(with_snapshot):
    # A mismatched type literal keeps loader parity: UNKNOWN_EVENT_TYPE
    # (INV-01), never a silent string comparison and never a raise.
    events = [Fill.model_construct(
        type=DATE, seq=1, event_id="e1", order_id="o1", fill_id="f1", qty="1", price="1",
    )]
    if with_snapshot:
        events.append(snapshot_event())
    report = validate_stream(with_events(fresh_stream(), events))
    assert_invalid(report, "UNKNOWN_EVENT_TYPE")
    assert report.first_violation is not None
    assert report.first_violation.invariant_id == "INV-01"


@pytest.mark.parametrize("with_snapshot", [False, True], ids=["no-snapshot", "with-snapshot"])
def test_date_string_in_snapshot_positions_returns_report(with_snapshot):
    base = fresh_stream()
    bad_snapshot = base.events[2].model_copy(update={"positions": {"XYZ": DATE}})
    events = [base.events[0], base.events[1], bad_snapshot] if with_snapshot else [bad_snapshot]
    assert_invalid(validate_stream(with_events(base, events)), "SCHEMA_VALIDATION_ERROR")


def test_date_string_currency_returns_report():
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"currency": DATE}),
    })
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


# ---------------------------------------------------------------------------
# R1-04 residual: reason-code mapping on both entries
# ---------------------------------------------------------------------------

def json_variant(mutate) -> bytes:
    document = json.loads(CI_A.read_bytes())
    mutate(document)
    return json.dumps(document).encode()


def loader_code(raw: bytes) -> str:
    try:
        stream = load_stream(raw)
    except InvalidInputError as exc:
        return exc.code
    report = validate_stream(stream)
    return report.reason.code if report.reason else report.status


def programmatic_code(stream: EventStream) -> str:
    report = validate_stream(stream)
    return report.reason.code if report.reason else report.status


@pytest.mark.parametrize("exponent", [-19, -1, 19, 100])
def test_exponent_outside_domain_is_schema_error_both_entries(exponent):
    raw = json_variant(lambda d: d["account"].update(currency_exponent=exponent))
    assert loader_code(raw) == "SCHEMA_VALIDATION_ERROR"
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"currency_exponent": exponent}),
    })
    assert programmatic_code(stream) == "SCHEMA_VALIDATION_ERROR"


@pytest.mark.parametrize("mutate,inject", [
    (
        lambda d: d["account"].update(opening_cash_minor=BOUND + 1),
        lambda s: s.model_copy(update={"account": s.account.model_copy(
            update={"opening_cash_minor": BOUND + 1})}),
    ),
    (
        # Single event: with later events present the loader's
        # identity check (NON_INCREASING_SEQ) fires first on the JSON
        # path — the documented loader/programmatic precedence split
        # (ADR-003). The magnitude mapping itself is NUMERIC on both.
        lambda d: d.update(events=[dict(d["events"][0], seq=BOUND + 1)]),
        lambda s: with_events(s, [s.events[0].model_copy(update={"seq": BOUND + 1})]),
    ),
    (
        lambda d: d["events"][2].update(cash_minor=BOUND + 1),
        lambda s: with_events(s, [s.events[2].model_copy(update={"cash_minor": BOUND + 1})]),
    ),
    (
        lambda d: (d["events"][0].update(qty="9" * 31), d["events"][1].update(qty="9" * 31)),
        lambda s: with_events(s, [
            s.events[0].model_copy(update={"qty": "9" * 31}),
            s.events[1].model_copy(update={"qty": "9" * 31}),
        ]),
    ),
    (
        lambda d: d["events"][1].update(price="9" * 31),
        lambda s: with_events(s, [s.events[0], s.events[1].model_copy(update={"price": "9" * 31})]),
    ),
], ids=["opening-cash", "seq", "snapshot-cash", "qty-31-digits", "price-31-digits"])
def test_magnitude_beyond_bound_is_numeric_range_both_entries(mutate, inject):
    assert loader_code(json_variant(mutate)) == "NUMERIC_RANGE_EXCEEDED"
    assert programmatic_code(inject(fresh_stream())) == "NUMERIC_RANGE_EXCEEDED"


def test_accumulation_overflow_is_numeric_range():
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"opening_cash_minor": 6 * 10**29}),
    })
    stream = with_events(stream, [CashAdjustment(
        type="CASH_ADJUSTMENT", seq=1, event_id="e1", adjustment_id="a1",
        amount_minor=6 * 10**29, kind="DEPOSIT",
    )])
    assert_invalid(validate_stream(stream), "NUMERIC_RANGE_EXCEEDED")


def test_bound_is_inclusive_exactly_10_pow_30_is_evaluated():
    # Exactly 10^30 is inside the supported domain: the stream is
    # evaluated (here FAIL on the snapshot mismatch), not rejected
    # for range.
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"opening_cash_minor": BOUND}),
    })
    report = validate_stream(stream)
    assert report.status == "FAIL"
    assert report.reason is None


def test_exponent_form_strings_are_schema_errors_both_entries():
    raw = json_variant(lambda d: d["events"][1].update(price="1E2"))
    assert loader_code(raw) == "SCHEMA_VALIDATION_ERROR"
    stream = with_events(fresh_stream(), [
        fresh_stream().events[0],
        fresh_stream().events[1].model_copy(update={"price": "1E2"}),
    ])
    assert programmatic_code(stream) == "SCHEMA_VALIDATION_ERROR"
````

## `tests/test_review_fixes.py`

````
"""Regression tests for the T014 independent-review findings (P1-1..P1-5, P2, P3)."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from cashinvariant import validate_stream
from cashinvariant.cli import main
from cashinvariant.io import InvalidInputError, load_stream
from test_ledger import event_stream
from test_oracle_contract import adjustment, fee, fill, order, snapshot

ROOT = Path(__file__).resolve().parents[1]


def fixture_bytes(name: str, mutate) -> bytes:
    document = json.loads((ROOT / "examples" / "fixtures" / name).read_bytes())
    mutate(document)
    return json.dumps(document).encode()


# --- P1-1: repeated ORDER_ACCEPTED -------------------------------------------------

def test_reset_probe_repeated_acceptance_is_invalid_input():
    """Reviewer probe `reset`: accept 2, fill 1, re-accept, fill 2 (3 > 2)."""
    def mutate(document):
        events = document["events"]
        events[0]["qty"] = "2"
        events.insert(3, dict(events[0], event_id="again"))
        for seq, event in enumerate(events, 1):
            event["seq"] = seq

    raw = fixture_bytes("CI-B-partial-fills.json", mutate)
    with pytest.raises(InvalidInputError) as error:
        load_stream(raw)
    assert error.value.code == "DUPLICATE_ORDER_ID"


def test_reset_probe_programmatic_stream_is_invalid_input():
    source = event_stream([
        order("o", qty="2"), fill("f1", "o", "1", "2.00"), snapshot(800, {"ABC": "1"}),
        order("o", qty="2"), fill("f2", "o", "2", "2.50"), snapshot(300, {"ABC": "3"}),
    ])
    report = validate_stream(source)
    assert report.status == "INVALID_INPUT"
    assert report.reason.code == "DUPLICATE_ORDER_ID"
    assert report.first_violation.invariant_id == "INV-01"
    assert report.trace_summary == []


@pytest.mark.parametrize("terminal", [
    {"type": "ORDER_CANCELLED", "order_id": "o"},
    {"type": "ORDER_REJECTED", "order_id": "o"},
    {"type": "ORDER_EXPIRED", "order_id": "o"},
])
def test_reacceptance_after_terminal_state_is_invalid_input(terminal):
    source = event_stream([order("o"), terminal, order("o"), snapshot(1000, {})])
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "DUPLICATE_ORDER_ID")


def test_reacceptance_after_full_fill_is_invalid_input():
    source = event_stream([
        order("o", qty="1"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
        order("o", qty="1"), snapshot(900, {"ABC": "1"}),
    ])
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "DUPLICATE_ORDER_ID")


# --- P1-2: duplicate fill / adjustment identities ----------------------------------

def test_duplicate_fill_probe_is_invalid_input():
    def mutate(document):
        document["events"][3]["fill_id"] = "f1"

    raw = fixture_bytes("CI-B-partial-fills.json", mutate)
    with pytest.raises(InvalidInputError) as error:
        load_stream(raw)
    assert error.value.code == "DUPLICATE_FILL_ID"


def test_duplicate_fill_id_programmatic_stream_is_invalid_input():
    source = event_stream([
        order("o", qty="2"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
        fill("f1", "o", "1", "1"), snapshot(800, {"ABC": "2"}),
    ])
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "DUPLICATE_FILL_ID")


def test_duplicate_adjustment_probe_is_invalid_input():
    def mutate(document):
        document["events"][2]["adjustment_id"] = document["events"][0]["adjustment_id"]

    raw = fixture_bytes("CI-D-deposit-withdraw.json", mutate)
    with pytest.raises(InvalidInputError) as error:
        load_stream(raw)
    assert error.value.code == "DUPLICATE_ADJUSTMENT_ID"


def test_duplicate_adjustment_id_programmatic_stream_is_invalid_input():
    source = event_stream([
        adjustment("a1", 10, "DEPOSIT"), snapshot(1010, {}),
        adjustment("a1", 5, "DEPOSIT"), snapshot(1015, {}),
    ])
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "DUPLICATE_ADJUSTMENT_ID")


def test_repeated_fee_references_to_one_fill_stay_legal():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), fee("fee1", "f1", 3), fee("fee2", "f1", 4),
        snapshot(893, {"ABC": "1"}),
    ], policy="end_of_stream")
    assert validate_stream(source).status == "PASS"


def test_duplicate_fee_id_stays_fail_inv08():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), fee("fee1", "f1", 3), fee("fee1", "f1", 3),
        snapshot(894, {"ABC": "1"}),
    ])
    report = validate_stream(source)
    assert report.status == "FAIL"
    assert (report.first_violation.invariant_id, report.first_violation.code) == (
        "INV-08", "INVALID_FEE_ASSOCIATION",
    )

# --- P1-3: snapshot fee-total mismatch fails (ADR-001) ------------------------------

def test_fees_probe_is_fail_with_fee_total_mismatch(tmp_path):
    """Reviewer probe `fees`: observed cumulative fees 1, shadow total 0."""
    def mutate(document):
        document["events"][2]["fees_total_minor"] = 1

    source = tmp_path / "fees.json"
    source.write_bytes(fixture_bytes("CI-A-valid-buy.json", mutate))
    report_path = tmp_path / "report.json"
    assert main(["audit", str(source), "--report", str(report_path)]) == 1
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "FAIL"
    assert payload["first_violation"]["invariant_id"] == "INV-08"
    assert payload["first_violation"]["code"] == "FEE_TOTAL_MISMATCH"
    assert payload["first_state_mismatch"]["expected_fees_total_minor"] == 0
    assert payload["first_state_mismatch"]["observed_fees_total_minor"] == 1
    assert payload["first_state_mismatch"]["causal_event_ids"] == ["e2"]


def test_fee_total_mismatch_programmatic_stream_fails():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), fee("fee1", "f1", 10),
        {**snapshot(890, {"ABC": "1"}), "fees_total_minor": 9},
    ], policy="end_of_stream")
    report = validate_stream(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "FEE_TOTAL_MISMATCH"
    assert report.first_violation.related_event_ids == ["e2", "e3", "e4"]


def test_matching_fee_total_still_passes():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), fee("fee1", "f1", 10),
        {**snapshot(890, {"ABC": "1"}), "fees_total_minor": 10},
    ], policy="end_of_stream")
    assert validate_stream(source).status == "PASS"


# --- P1-4: snapshot_policy "none" coverage (ADR-002) --------------------------------

def test_none_probe_opening_snapshot_only_is_incomplete(tmp_path):
    """Reviewer probe `none`: opening snapshot, then a buy, no later snapshot."""
    def mutate(document):
        events = document["events"]
        document["coverage"]["snapshot_policy"] = "none"
        events.insert(0, dict(events[2], seq=0, event_id="start", cash_minor=10383, positions={}))
        events.pop()

    source = tmp_path / "none.json"
    source.write_bytes(fixture_bytes("CI-A-valid-buy.json", mutate))
    report_path = tmp_path / "report.json"
    assert main(["audit", str(source), "--report", str(report_path)]) == 3
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "INCOMPLETE"
    assert payload["reason"]["code"] == "SNAPSHOT_COVERAGE_GAP"


def test_none_policy_with_snapshot_after_last_financial_event_passes():
    source = event_stream([
        snapshot(1000, {}), order("o"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
    ], policy="none")
    assert validate_stream(source).status == "PASS"


def test_none_policy_opening_snapshot_suffices_without_financial_events():
    source = event_stream([snapshot(1000, {}), order("o")], policy="none")
    assert validate_stream(source).status == "PASS"


def test_none_policy_snapshot_before_later_fee_is_incomplete():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}), fee("fee1", "f1", 5),
    ], policy="none")
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INCOMPLETE", "SNAPSHOT_COVERAGE_GAP")

# --- P1-5: numeric bounds ------------------------------------------------------------

def test_bounds_probe_exponent_5000_is_invalid_input_with_report(tmp_path):
    """Reviewer probe `bounds`: exponent 5000 previously crashed with no report."""
    def mutate(document):
        document["account"]["currency_exponent"] = 5000

    source = tmp_path / "bounds.json"
    source.write_bytes(fixture_bytes("CI-A-valid-buy.json", mutate))
    report_path = tmp_path / "report.json"
    assert main(["audit", str(source), "--report", str(report_path)]) == 2
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "INVALID_INPUT"
    assert payload["reason"]["code"] == "SCHEMA_VALIDATION_ERROR"


def test_exponent_above_18_rejected_by_loader():
    def mutate(document):
        document["account"]["currency_exponent"] = 19

    with pytest.raises(InvalidInputError) as error:
        load_stream(fixture_bytes("CI-A-valid-buy.json", mutate))
    assert error.value.code == "SCHEMA_VALIDATION_ERROR"


def test_exponent_18_is_supported():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), snapshot(1000, {"ABC": "1"}),
    ], cash=10**18 + 1000, exponent=18)
    assert validate_stream(source).status == "PASS"


def test_huge_qty_times_price_is_numeric_range_exceeded(tmp_path):
    def mutate(document):
        document["events"][0]["qty"] = "100000000000000000000000000000000"
        document["events"][1]["qty"] = "100000000000000000000000000000000"

    source = tmp_path / "huge.json"
    source.write_bytes(fixture_bytes("CI-A-valid-buy.json", mutate))
    report_path = tmp_path / "report.json"
    assert main(["audit", str(source), "--report", str(report_path)]) == 2
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "INVALID_INPUT"
    assert payload["reason"]["code"] == "NUMERIC_RANGE_EXCEEDED"


def test_notional_just_above_bound_is_numeric_range_exceeded():
    # Notional 1000000000000000000000000000100 > 10^30, caught after exact replay.
    source = event_stream([
        order("o", qty="10000000000000000000000000001"),
        fill("f1", "o", "10000000000000000000000000001", "1"),
        snapshot(0, {"ABC": "10000000000000000000000000001"}),
    ], cash=10**30)
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "NUMERIC_RANGE_EXCEEDED")


def test_notional_exactly_at_bound_is_supported():
    source = event_stream([
        order("o", qty="10000000000000000000000000000"),
        fill("f1", "o", "10000000000000000000000000000", "1"),
        snapshot(0, {"ABC": "10000000000000000000000000000"}),
    ], cash=10**30)
    assert validate_stream(source).status == "PASS"


def test_running_cash_above_bound_is_numeric_range_exceeded():
    source = event_stream([
        adjustment("a1", 6 * 10**29, "DEPOSIT"), adjustment("a2", 6 * 10**29, "DEPOSIT"),
    ], policy="end_of_stream")
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "NUMERIC_RANGE_EXCEEDED")


def test_oversized_snapshot_cash_is_numeric_range_exceeded():
    source = event_stream([snapshot(10**31, {})])
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "NUMERIC_RANGE_EXCEEDED")


def test_programmatic_exponent_bypass_is_schema_validation_error():
    # FIX-P052-07 (R1-02): the structural contract mirror rejects an
    # out-of-range exponent with SCHEMA_VALIDATION_ERROR, matching the
    # JSON loader, instead of the former NUMERIC_RANGE_EXCEEDED.
    source = event_stream([snapshot(1000, {})])
    source.account = source.account.model_copy(update={"currency_exponent": 5000})
    report = validate_stream(source)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "SCHEMA_VALIDATION_ERROR")

# --- P2-1: snapshot evidence qualification (ADR-003) --------------------------------

def test_derived_probe_evidence_is_qualified_in_json_and_html(tmp_path):
    """Reviewer probe `derived`: engine_calculated evidence must be labeled."""
    def mutate(document):
        document["events"][2]["source_kind"] = "engine_calculated"

    source = tmp_path / "derived.json"
    source.write_bytes(fixture_bytes("CI-A-valid-buy.json", mutate))
    report_path, html_path = tmp_path / "report.json", tmp_path / "report.html"
    assert main(["audit", str(source), "--report", str(report_path), "--html", str(html_path)]) == 0
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "PASS"
    # FIX-P052-08 additive field: CI-A's snapshot covers its fill, derived.
    assert payload["snapshot_evidence"] == {
        "source_kinds": ["engine_calculated"], "independent_external_proof": False,
        "covering_snapshot_present": True,
    }
    assert "does not constitute independent external proof" in html_path.read_text()


def test_engine_reported_evidence_is_independent_without_warning():
    from cashinvariant.export import render_html
    from cashinvariant.ui.components import evidence_warning

    stream = load_stream(ROOT / "examples" / "fixtures" / "CI-A-valid-buy.json")
    report = validate_stream(stream)
    assert report.snapshot_evidence.independent_external_proof is True
    assert evidence_warning(report) is None
    assert "independent external proof" not in render_html(report, stream)


def test_exporter_normalized_only_is_not_independent():
    source = event_stream([{**snapshot(1000, {}), "source_kind": "exporter_normalized"}])
    report = validate_stream(source)
    assert report.snapshot_evidence.source_kinds == ["exporter_normalized"]
    assert report.snapshot_evidence.independent_external_proof is False


# --- P2-2: invariant results in JSON -------------------------------------------------

def test_invariant_results_are_in_json_report():
    from cashinvariant.report import serialize_report

    report = validate_stream(load_stream(ROOT / "examples" / "fixtures" / "CI-G-cash-update-dropped.json"))
    payload = json.loads(serialize_report(report))
    results = payload["invariant_results"]
    assert [entry["invariant_id"] for entry in results] == [f"INV-{n:02d}" for n in range(1, 11)]
    by_id = {entry["invariant_id"]: entry for entry in results}
    assert by_id["INV-06"] == {"invariant_id": "INV-06", "status": "FAIL", "trigger_count": 1, "first_seq": 4}
    assert by_id["INV-04"] == {"invariant_id": "INV-04", "status": "FAIL", "trigger_count": 1, "first_seq": 5}
    assert by_id["INV-03"] == {"invariant_id": "INV-03", "status": "PASS", "trigger_count": 0, "first_seq": None}


def test_trigger_counts_count_every_trigger():
    source = event_stream([
        order("o", qty="1"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
        fill("f2", "o", "1", "1"), snapshot(800, {"ABC": "2"}),
        fill("f3", "o", "1", "1"), snapshot(700, {"ABC": "3"}),
    ])
    report = validate_stream(source)
    inv03 = report.invariant_results[2]
    assert (inv03.status, inv03.trigger_count, inv03.first_seq) == ("FAIL", 2, 4)


def test_coverage_gap_summary_carries_first_uncovered_seq():
    source = event_stream([adjustment("a", 1, "DEPOSIT")], policy="none")
    report = validate_stream(source)
    inv10 = report.invariant_results[9]
    assert (inv10.status, inv10.trigger_count, inv10.first_seq) == ("INCOMPLETE", 1, 1)


# --- P2-3: timeline detail, matrix counts, rebate demo -------------------------------

def test_timeline_shows_fill_economics_and_position_change():
    from cashinvariant.ui.components import timeline_rows

    stream = load_stream(ROOT / "examples" / "fixtures" / "CI-G-cash-update-dropped.json")
    rows = timeline_rows(validate_stream(stream), stream.account)
    fill_row = rows[3]
    assert fill_row["Fill / fee detail"] == "f2 · 2250 @ 100.01 · notional USD 225022.50"
    assert fill_row["Position change"] == "ABC +2250"
    assert rows[0]["Fill / fee detail"] == "o1 BUY 2500 ABC"


def test_timeline_shows_fee_linkage_and_matrix_trigger_counts():
    from cashinvariant.ui.components import invariant_rows, timeline_rows

    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), fee("fee1", "f1", 5), snapshot(895, {"ABC": "1"}),
    ], policy="end_of_stream")
    report = validate_stream(source)
    rows = timeline_rows(report, source.account)
    assert rows[2]["Fill / fee detail"] == "fee1 → f1 · USD 0.05"
    matrix = {row["Invariant"]: row for row in invariant_rows(report)}
    assert matrix["INV-08"]["Triggers"] == "0"


def test_rebate_demo_is_synthetic_and_passes():
    from cashinvariant.ui.app import REBATE_DEMO_LABEL, audit_input, rebate_demo_bytes

    assert "demo" in REBATE_DEMO_LABEL.lower()
    report, stream = audit_input(rebate_demo_bytes())
    assert report.status == "PASS"
    assert report.totals.fees_total_minor == -50
    assert stream.account.account_id == "SYNTH-DEMO-REBATE"


def test_html_timeline_and_matrix_show_detail():
    from cashinvariant.export import render_html

    stream = load_stream(ROOT / "examples" / "fixtures" / "CI-G-cash-update-dropped.json")
    html = render_html(validate_stream(stream), stream)
    assert "f2 · 2250 @ 100.01 · notional USD 225022.50" in html
    assert "ABC +2250" in html
    assert "<th scope=\"col\">Triggers</th>" in html


# --- FIX-P052-06 (T014-R2 P2-1): programmatic totality for oversized ints -----------

HUGE = 10**5000


def _assert_structured_numeric_range(report):
    from cashinvariant.report import serialize_report

    assert (report.status, report.reason.code) == ("INVALID_INPUT", "NUMERIC_RANGE_EXCEEDED")
    assert report.trace_summary == []
    assert len(report.reason.message) < 200
    payload = json.loads(serialize_report(report))
    assert payload["status"] == "INVALID_INPUT"
    assert payload["reason"]["code"] == "NUMERIC_RANGE_EXCEEDED"
    assert json.loads(report.model_dump_json())["status"] == "INVALID_INPUT"


def test_programmatic_huge_seq_is_numeric_range_exceeded():
    source = event_stream([snapshot(1000, {})])
    source.events[0] = source.events[0].model_copy(update={"seq": HUGE})
    report = validate_stream(source)
    _assert_structured_numeric_range(report)
    assert report.input_sha256 is not None and len(report.input_sha256) == 64
    assert validate_stream(source).input_sha256 == report.input_sha256


def test_programmatic_huge_seq_assignment_is_numeric_range_exceeded():
    """Reviewer R2 reproduction: direct attribute assignment, no digest supplied."""
    from cashinvariant.export import render_html

    source = event_stream([snapshot(1000, {})])
    source.events[0].seq = HUGE
    report = validate_stream(source)
    _assert_structured_numeric_range(report)
    assert "INVALID_INPUT" in render_html(report, source)


def test_programmatic_huge_opening_cash_is_numeric_range_exceeded():
    for opening in (HUGE, -HUGE):
        source = event_stream([snapshot(1000, {})])
        source.account = source.account.model_copy(update={"opening_cash_minor": opening})
        _assert_structured_numeric_range(validate_stream(source))


def test_programmatic_fill_with_huge_notional_is_numeric_range_exceeded():
    huge_qty = "1" + "0" * 5000
    by_qty = event_stream([
        order("o", qty=huge_qty), fill("f1", "o", huge_qty, "1"), snapshot(1000, {"ABC": huge_qty}),
    ])
    _assert_structured_numeric_range(validate_stream(by_qty))
    by_price = event_stream([
        order("o"), fill("f1", "o", "1", huge_qty), snapshot(1000, {"ABC": "1"}),
    ])
    _assert_structured_numeric_range(validate_stream(by_price))


def test_programmatic_huge_amount_fields_are_numeric_range_exceeded():
    cases = [
        event_stream([adjustment("a1", HUGE, "DEPOSIT")]),
        event_stream([order("o"), fill("f1", "o", "1", "1"), fee("fee1", "f1", HUGE)]),
        event_stream([snapshot(HUGE, {})]),
        event_stream([{**snapshot(1000, {}), "fees_total_minor": HUGE}]),
    ]
    for source in cases:
        _assert_structured_numeric_range(validate_stream(source))


def test_duplicate_event_id_at_huge_seq_is_structured():
    """Reviewer R2 reproduction: duplicate ID at seq 10^5000 with digest supplied."""
    source = event_stream([snapshot(1000, {}), snapshot(1000, {})])
    source.events[1] = source.events[1].model_copy(
        update={"event_id": source.events[0].event_id, "seq": HUGE}
    )
    _assert_structured_numeric_range(validate_stream(source, input_sha256="0" * 64))
    _assert_structured_numeric_range(validate_stream(source))


def test_identity_message_clips_huge_seq():
    from cashinvariant.invariants import identity_error

    source = event_stream([snapshot(1000, {}), snapshot(1000, {})])
    source.events[1] = source.events[1].model_copy(
        update={"event_id": source.events[0].event_id, "seq": HUGE}
    )
    violation, reason = identity_error(source)
    assert reason.code == "DUPLICATE_EVENT_ID"
    assert "bits" in reason.message and len(reason.message) < 200
    assert violation.seq == HUGE


def test_canonical_digest_unchanged_for_bounded_streams():
    from hashlib import sha256

    source = event_stream([order("o"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"})])
    canonical = json.dumps(
        source.model_dump(mode="json", warnings=False), sort_keys=True,
        separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")
    assert validate_stream(source).input_sha256 == sha256(canonical).hexdigest()


def test_programmatic_structural_corruption_is_structured():
    from cashinvariant.report import serialize_report

    cases = []
    bad_qty = event_stream([order("o"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"})])
    bad_qty.events[1] = bad_qty.events[1].model_copy(update={"qty": "not-a-number"})
    cases.append(bad_qty)
    bad_seq = event_stream([snapshot(1000, {})])
    bad_seq.events[0] = bad_seq.events[0].model_copy(update={"seq": "5"})
    cases.append(bad_seq)
    bad_kind = event_stream([snapshot(1000, {})])
    bad_kind.events[0] = bad_kind.events[0].model_copy(update={"source_kind": "guessed"})
    cases.append(bad_kind)
    bad_position = event_stream([snapshot(1000, {"ABC": "1"})])
    bad_position.events[0] = bad_position.events[0].model_copy(update={"positions": {"ABC": "1e5"}})
    cases.append(bad_position)
    cases.append(event_stream([snapshot(1000, {})]).model_copy(update={"events": [42]}))
    for source in cases:
        report = validate_stream(source)
        assert (report.status, report.reason.code) == ("INVALID_INPUT", "SCHEMA_VALIDATION_ERROR")
        assert json.loads(serialize_report(report))["status"] == "INVALID_INPUT"


# --- FIX-P052-06 (T014-R2 P3-1): covering-snapshot independent proof -----------------

def test_mixed_provenance_covering_snapshot_governs_proof():
    from cashinvariant.ui.components import evidence_warning

    derived_cover = event_stream([
        snapshot(1000, {}), order("o"), fill("f1", "o", "1", "1"),
        {**snapshot(900, {"ABC": "1"}), "source_kind": "engine_calculated"},
    ])
    report = validate_stream(derived_cover)
    assert report.status == "PASS"
    assert report.snapshot_evidence.source_kinds == ["engine_reported", "engine_calculated"]
    assert report.snapshot_evidence.independent_external_proof is False
    assert "does not constitute independent external proof" in evidence_warning(report)

    reported_cover = event_stream([
        {**snapshot(1000, {}), "source_kind": "engine_calculated"}, order("o"),
        fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
    ])
    report = validate_stream(reported_cover)
    assert report.snapshot_evidence.independent_external_proof is True
    assert evidence_warning(report) is None


def test_reported_cover_followed_by_nonfinancial_event_stays_proof():
    source = event_stream([
        order("o"), fill("f1", "o", "1", "1"), snapshot(900, {"ABC": "1"}), order("later"),
    ], policy="none")
    report = validate_stream(source)
    assert report.status == "PASS"
    assert report.snapshot_evidence.independent_external_proof is True


# --- P3: dependency notices -----------------------------------------------------------

def test_third_party_notices_cover_full_lock():
    lock_names = [
        line.split("==")[0]
        for line in (ROOT / "requirements.lock").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text()
    assert len(lock_names) == 47
    for name in lock_names:
        assert f"| {name} |" in notices
    assert "scripts/generate_notices.py" in notices
````

## `tests/test_schema.py`

````
"""Golden examples for both frozen wire contracts."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from cashinvariant.schema import AuditReport, EventStream


GOLDEN_EVENTS = {
    "schema": "cashinvariant.events/v1",
    "account": {
        "account_id": "SYNTH-CASH-01", "mode": "CASH_LONG_ONLY", "currency": "USD",
        "currency_exponent": 2, "rounding": "ROUND_HALF_EVEN",
        "opening_cash_minor": 25000100, "opening_positions": {},
    },
    "coverage": {"complete": True, "snapshot_policy": "after_each_financial_event"},
    "events": [
        {"seq": 1, "event_id": "e1", "type": "ORDER_ACCEPTED", "order_id": "o1",
         "side": "BUY", "instrument": "ABC", "qty": "2500"},
        {"seq": 2, "event_id": "e2", "type": "FILL", "fill_id": "f1", "order_id": "o1",
         "qty": "250", "price": "100.00"},
        {"seq": 3, "event_id": "e3", "type": "ACCOUNT_SNAPSHOT", "cash_minor": 22500100,
         "positions": {"ABC": "250"}, "source_kind": "engine_reported"},
        {"seq": 4, "event_id": "e4", "type": "FILL", "fill_id": "f2", "order_id": "o1",
         "qty": "2250", "price": "100.01"},
        {"seq": 5, "event_id": "e5", "type": "ACCOUNT_SNAPSHOT", "cash_minor": 22500100,
         "positions": {"ABC": "2500"}, "source_kind": "engine_reported"},
        {"seq": 6, "event_id": "e6", "type": "ORDER_REJECTED", "order_id": "o2"},
        {"seq": 7, "event_id": "e7", "type": "ORDER_CANCELLED", "order_id": "o3"},
        {"seq": 8, "event_id": "e8", "type": "ORDER_EXPIRED", "order_id": "o4"},
        {"seq": 9, "event_id": "e9", "type": "FEE", "fee_id": "fee1", "fill_id": "f2",
         "amount_minor": -10, "currency": "USD"},
        {"seq": 10, "event_id": "e10", "type": "CASH_ADJUSTMENT", "adjustment_id": "a1",
         "amount_minor": 100, "kind": "DEPOSIT"},
    ],
}

GOLDEN_REPORT = {
    "schema": "cashinvariant.report/v1",
    "status": "FAIL",
    "input_sha256": "a" * 64,
    "event_count": 5,
    "first_violation": {
        "seq": 4, "event_id": "e4", "invariant_id": "INV-06", "code": "CASH_LIMIT_BREACH",
        "expected_cash_minor": -2150, "currency": "USD", "related_event_ids": ["e1", "e2", "e4"],
    },
    "first_state_mismatch": {
        "seq": 5, "event_id": "e5", "expected_cash_minor": -2150,
        "observed_cash_minor": 22500100, "delta_minor": 22502250, "currency": "USD",
        "causal_event_ids": ["e4"],
    },
    # ADR-003 wire additions (review P2-1/P2-2): evidence qualification and
    # per-invariant summaries for the 5-event truncation above.
    # FIX-P052-08 additive field: the seq-5 snapshot covers the seq-4 fill.
    "snapshot_evidence": {
        "source_kinds": ["engine_reported"], "independent_external_proof": True,
        "covering_snapshot_present": True,
    },
    "invariant_results": [
        {"invariant_id": "INV-01", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-02", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-03", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-04", "status": "FAIL", "trigger_count": 1, "first_seq": 5},
        {"invariant_id": "INV-05", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-06", "status": "FAIL", "trigger_count": 1, "first_seq": 4},
        {"invariant_id": "INV-07", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-08", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-09", "status": "PASS", "trigger_count": 0, "first_seq": None},
        {"invariant_id": "INV-10", "status": "PASS", "trigger_count": 0, "first_seq": None},
    ],
}


def published_schema(name):
    path = Path(__file__).resolve().parents[1] / "schemas" / f"{name}-v1.schema.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(("name", "model", "golden"), [
    ("events", EventStream, GOLDEN_EVENTS),
    ("report", AuditReport, GOLDEN_REPORT),
])
def test_frozen_schema_and_golden_json(name, model, golden):
    schema = published_schema(name)
    assert schema == {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **model.model_json_schema(),
    }
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(golden)
    assert json.loads(model.model_validate_json(json.dumps(golden)).model_dump_json(
        exclude_unset=True
    )) == golden


@pytest.mark.parametrize(("path", "value"), [
    (("schema",), "cashinvariant.events/v2"),
    (("extra",), None),
    (("account", "mode"), "MARGIN"),
    (("account", "currency"), "USD\n"),
    (("account", "currency_exponent"), True),
    (("account", "currency_exponent"), -1),
    (("account", "rounding"), "ROUND_UP"),
    (("account", "opening_cash_minor"), 100.0),
    (("account", "opening_cash_minor"), "100"),
    (("account", "opening_positions"), {"ABC": 1.0}),
    (("coverage", "complete"), 1),
    (("coverage", "snapshot_policy"), "unknown"),
    (("events", 0, "qty"), 2),
    (("events", 0, "qty"), "0.00"),
    (("events", 0, "side"), "buy"),
    (("events", 1, "price"), 100.0),
    (("events", 1, "price"), " 100.00"),
    (("events", 1, "price"), "100.00\n"),
    (("events", 1, "price"), "1e2"),
    (("events", 1, "seq"), True),
    (("events", 1, "currency"), "USD"),
    (("events", 2, "source_kind"), "external"),
    (("events", 2, "fees_total_minor"), "0"),
    (("events", 5, "type"), "MISSING"),
    (("events", 8, "amount_minor"), False),
    (("events", 9, "kind"), "WIRE"),
])
def test_rejects_invalid_event_json(path, value):
    document = json.loads(json.dumps(GOLDEN_EVENTS))
    target = document
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value

    with pytest.raises(ValidationError):
        EventStream.model_validate_json(json.dumps(document))


@pytest.mark.parametrize(("status", "code"), [
    ("INCOMPLETE", "SNAPSHOT_COVERAGE_GAP"),
    ("INVALID_INPUT", "INVALID_JSON"),
])
def test_report_requires_matching_reason(status, code):
    report = {**GOLDEN_REPORT, "status": status}
    validator = Draft202012Validator(published_schema("report"))
    assert not validator.is_valid(report)
    with pytest.raises(ValidationError, match="requires a reason"):
        AuditReport.model_validate(report)

    report["reason"] = {"code": code, "message": "Synthetic report reason"}
    assert validator.is_valid(report)
    AuditReport.model_validate(report)


@pytest.mark.parametrize(("field", "value"), [
    ("status", "UNKNOWN"),
    ("input_sha256", "a" * 64 + "\n"),
    ("event_count", "5"),
    ("reason", {"code": "UNKNOWN", "message": "Unknown code"}),
])
def test_rejects_invalid_report_json(field, value):
    with pytest.raises(ValidationError):
        AuditReport.model_validate_json(json.dumps({**GOLDEN_REPORT, field: value}))
````
