from pathlib import Path
import subprocess
import sys

import pytest

from cashinvariant import validate_stream
from cashinvariant.io import InvalidInputError, load_stream
from cashinvariant.ledger import replay


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "examples" / "fixtures"


@pytest.mark.parametrize(("name", "status", "code", "seq"), [
    ("CI-A-valid-buy", "PASS", None, None),
    ("CI-B-partial-fills", "PASS", None, None),
    ("CI-C-buy-then-sell", "PASS", None, None),
    ("CI-D-deposit-withdraw", "PASS", None, None),
    ("CI-E-rejected-order", "PASS", None, None),
    ("CI-F-partial-then-cancel", "PASS", None, None),
    ("CI-G-cash-update-dropped", "FAIL", "CASH_LIMIT_BREACH", 4),
    ("CI-H-fee-overdraft", "FAIL", "CASH_LIMIT_BREACH", 4),
    ("CI-I-overfill", "FAIL", "OVERFILL", 4),
    ("CI-J-oversell", "FAIL", "POSITION_LIMIT_BREACH", 2),
    ("CI-K-duplicate-fee", "FAIL", "INVALID_FEE_ASSOCIATION", 6),
    ("CI-L-missing-snapshot", "INCOMPLETE", "SNAPSHOT_COVERAGE_GAP", None),
    ("CI-M-duplicate-event-id", "INVALID_INPUT", "DUPLICATE_EVENT_ID", None),
    ("CI-N-unknown-event-type", "INVALID_INPUT", "UNKNOWN_EVENT_TYPE", None),
])
def test_golden_status(name, status, code, seq):
    path = FIXTURES / f"{name}.json"
    if status == "INVALID_INPUT":
        with pytest.raises(InvalidInputError) as error:
            load_stream(path)
        assert (error.value.status, error.value.code) == (status, code)
        return

    report = validate_stream(load_stream(path))
    assert report.status == status
    if seq is not None:
        assert (report.first_violation.code, report.first_violation.seq) == (code, seq)
    else:
        assert report.first_violation is None
        assert (report.reason and report.reason.code) == code


@pytest.mark.parametrize(("name", "balances"), [
    ("CI-A-valid-buy", [(-600, {"ABC": "2"})]),
    ("CI-B-partial-fills", [(-200, {"ABC": "1"}), (-700, {"ABC": "3"})]),
    ("CI-C-buy-then-sell", [(-600, {"ABC": "2"}), (200, {"ABC": "0"})]),
    ("CI-D-deposit-withdraw", [(500, {}), (300, {})]),
    ("CI-E-rejected-order", [(0, {})]),
    ("CI-F-partial-then-cancel", [(-200, {"ABC": "1"})]),
])
def test_golden_balances(name, balances):
    stream = load_stream(FIXTURES / f"{name}.json")
    report = validate_stream(stream)
    assert [
        (row.expected_cash_minor - stream.account.opening_cash_minor, row.expected_positions)
        for row in report.trace_summary if row.event_type == "ACCOUNT_SNAPSHOT"
    ] == balances


@pytest.mark.parametrize(("name", "expected"), [
    ("CI-B-partial-fills", [("PARTIALLY_FILLED", 1, 2), ("FILLED", 3, 0)]),
    ("CI-E-rejected-order", [("REJECTED", 0, None)]),
    ("CI-F-partial-then-cancel", [("PARTIALLY_FILLED", 1, 2), ("CANCELLED", 1, 2)]),
])
def test_golden_order_progress(name, expected):
    ledger = replay(load_stream(FIXTURES / f"{name}.json"))
    assert [
        (step.order_after.status, step.order_after.filled_qty, step.order_after.remaining_qty)
        for step in ledger.trace if step.order_after is not None and step.order_after.status != "ACCEPTED"
    ] == expected


def test_cash_update_dropped_witnesses():
    report = validate_stream(load_stream(FIXTURES / "CI-G-cash-update-dropped.json"))
    assert report.first_violation.model_dump(exclude_defaults=True) == {
        "seq": 4,
        "event_id": "e4",
        "invariant_id": "INV-06",
        "code": "CASH_LIMIT_BREACH",
        "expected_cash_minor": -2150,
        "currency": "USD",
        "related_event_ids": ["e1", "e2", "e4"],
    }
    assert report.first_state_mismatch.model_dump(exclude_defaults=True) == {
        "seq": 5,
        "event_id": "e5",
        "expected_cash_minor": -2150,
        "observed_cash_minor": 22500100,
        "delta_minor": 22502250,
        "currency": "USD",
        "source_kind": "engine_reported",
        "causal_event_ids": ["e4"],
    }
    assert report.trace_summary[-1].expected_positions == {"ABC": "2500"}
    assert report.trace_summary[-1].observed_positions == {"ABC": "2500"}


def test_synthetic_exporter():
    output = subprocess.check_output([sys.executable, ROOT / "examples" / "emit_synthetic_rl_env.py"])
    assert validate_stream(load_stream(output)).status == "PASS"
