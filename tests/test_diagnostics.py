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
