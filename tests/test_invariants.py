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
