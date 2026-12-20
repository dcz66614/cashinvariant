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
