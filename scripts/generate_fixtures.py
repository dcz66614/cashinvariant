"""Generate the fourteen synthetic CashInvariant golden fixtures."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random


FIXTURES = Path(__file__).resolve().parents[1] / "examples" / "fixtures"


def order(qty, order_id="o1", side="BUY"):
    return dict(type="ORDER_ACCEPTED", order_id=order_id, side=side, instrument="ABC", qty=qty)


def fill(qty, price, fill_id="f1", order_id="o1"):
    return dict(type="FILL", fill_id=fill_id, order_id=order_id, qty=qty, price=price)


def fee(amount):
    return dict(type="FEE", fee_id="fee1", fill_id="f1", amount_minor=amount, currency="USD")


def adjustment(adjustment_id, amount, kind):
    return dict(type="CASH_ADJUSTMENT", adjustment_id=adjustment_id, amount_minor=amount, kind=kind)


def snapshot(cash, qty="0", fees=None):
    event = dict(
        type="ACCOUNT_SNAPSHOT", cash_minor=cash, positions={"ABC": qty} if qty != "0" else {},
        source_kind="engine_reported",
    )
    if fees is not None:
        event["fees_total_minor"] = fees
    return event


def stream(case, cash, *events, positions=None):
    return {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": f"SYNTH-CI-{case}",
            "mode": "CASH_LONG_ONLY",
            "currency": "USD",
            "currency_exponent": 2,
            "rounding": "ROUND_HALF_EVEN",
            "opening_cash_minor": cash,
            "opening_positions": positions or {},
        },
        "coverage": {"complete": True, "snapshot_policy": "after_each_financial_event"},
        "events": [
            {"seq": seq, "event_id": f"e{seq}", **event}
            for seq, event in enumerate(events, 1)
        ],
    }


def fixtures(seed):
    cash = Random(seed).randint(10_000, 20_000)
    return {
        "CI-A-valid-buy": stream("A", cash, order("2"), fill("2", "3.00"), snapshot(cash - 600, "2")),
        "CI-B-partial-fills": stream(
            "B", cash, order("3"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            fill("2", "2.50", "f2"), snapshot(cash - 700, "3"),
        ),
        "CI-C-buy-then-sell": stream(
            "C", cash, order("2"), fill("2", "3.00"), snapshot(cash - 600, "2"),
            order("2", "o2", "SELL"), fill("2", "4.00", "f2", "o2"), snapshot(cash + 200),
        ),
        "CI-D-deposit-withdraw": stream(
            "D", cash, adjustment("a1", 500, "DEPOSIT"), snapshot(cash + 500),
            adjustment("a2", -200, "WITHDRAWAL"), snapshot(cash + 300),
        ),
        "CI-E-rejected-order": stream("E", cash, dict(type="ORDER_REJECTED", order_id="o1"), snapshot(cash)),
        "CI-F-partial-then-cancel": stream(
            "F", cash, order("3"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            dict(type="ORDER_CANCELLED", order_id="o1"),
        ),
        "CI-G-cash-update-dropped": stream(
            "G", 25_000_100, order("2500"), fill("250", "100.00"), snapshot(22_500_100, "250"),
            fill("2250", "100.01", "f2"), snapshot(22_500_100, "2500"),
        ),
        "CI-H-fee-overdraft": stream(
            "H", 105, order("1"), fill("1", "1.00"), snapshot(5, "1"), fee(6), snapshot(-1, "1", 6),
        ),
        "CI-I-overfill": stream(
            "I", cash, order("2"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            fill("2", "2.00", "f2"), snapshot(cash - 600, "3"),
        ),
        "CI-J-oversell": stream(
            "J", cash, order("2", side="SELL"), fill("2", "3.00"), snapshot(cash + 600, "-1"),
            positions={"ABC": "1"},
        ),
        "CI-K-duplicate-fee": stream(
            "K", cash, order("1"), fill("1", "2.00"), snapshot(cash - 200, "1"),
            fee(3), snapshot(cash - 203, "1", 3), fee(3), snapshot(cash - 206, "1", 6),
        ),
        "CI-L-missing-snapshot": stream(
            "L", cash, order("2"), fill("1", "2.00"), snapshot(cash - 200, "1"), fill("1", "2.00", "f2"),
        ),
        "CI-M-duplicate-event-id": stream("M", cash, order("1"), {**snapshot(cash), "event_id": "e1"}),
        "CI-N-unknown-event-type": stream("N", cash, dict(type="MARK"), snapshot(cash)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args()
    FIXTURES.mkdir(parents=True, exist_ok=True)
    print(f"seed={args.seed}")
    for name, fixture in fixtures(args.seed).items():
        raw = (json.dumps(fixture, indent=2, sort_keys=True) + "\n").encode("utf-8")
        path = FIXTURES / f"{name}.json"
        path.write_bytes(raw)
        print(f"{sha256(raw).hexdigest()}  examples/fixtures/{path.name}")


if __name__ == "__main__":
    main()
