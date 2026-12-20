import json
from pathlib import Path

import pytest

from cashinvariant import validate_stream
from cashinvariant.io import load_stream
from oracle.reference_ledger import replay as reference_replay


FIXTURES = Path(__file__).resolve().parents[2] / "examples" / "fixtures"


def audit(source):
    return validate_stream(load_stream(json.dumps(source).encode()))


def load_fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_bytes())


def update_last_snapshot(source):
    *preceding, snapshot = source["events"]
    state = reference_replay({**source, "events": preceding})
    snapshot.update(
        cash_minor=state.cash_minor,
        positions={symbol: format(qty, "f") for symbol, qty in state.positions.items()},
        fees_total_minor=state.fees_total_minor,
    )


@pytest.mark.parametrize(("field", "opening_field", "code"), [
    pytest.param("cash_minor", "opening_cash_minor", "CASH_MISMATCH", id="dropped-cash-deduction"),
    pytest.param("positions", "opening_positions", "POSITION_MISMATCH", id="stale-position"),
])
def test_stale_buy_snapshot(field, opening_field, code):
    source = load_fixture("CI-A-valid-buy")
    assert audit(source).status == "PASS"

    source["events"][-1][field] = source["account"][opening_field]
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == code
    assert report.first_state_mismatch.event_id == source["events"][-1]["event_id"]


def test_duplicate_fee():
    source = load_fixture("CI-K-duplicate-fee")
    events = source["events"]
    del events[-2:]
    assert audit(source).status == "PASS"

    fee, snapshot = events[-2:]
    events.extend([{**fee, "seq": 6, "event_id": "e6"}, {**snapshot, "seq": 7, "event_id": "e7"}])
    update_last_snapshot(source)
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "INVALID_FEE_ASSOCIATION"
    assert report.first_violation.event_id == "e6"
    assert report.first_state_mismatch is None


def test_overfill():
    source = load_fixture("CI-A-valid-buy")
    assert audit(source).status == "PASS"

    source["events"][0]["qty"] = "1"
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "OVERFILL"
    assert report.first_state_mismatch is None


def test_oversell():
    source = load_fixture("CI-C-buy-then-sell")
    assert audit(source).status == "PASS"

    sell_order, sell_fill, _ = source["events"][-3:]
    sell_order["qty"] = sell_fill["qty"] = "3"
    update_last_snapshot(source)
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "POSITION_LIMIT_BREACH"
    assert report.first_state_mismatch is None
