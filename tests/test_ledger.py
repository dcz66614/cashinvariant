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
