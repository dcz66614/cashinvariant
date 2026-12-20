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
