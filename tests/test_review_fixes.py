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
