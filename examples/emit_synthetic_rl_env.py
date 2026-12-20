"""Emit one synthetic trading-environment step as CashInvariant JSON on stdout."""

import json


def synthetic_episode():
    opening_cash = 10_000
    price_minor = 250
    quantity = 2

    # A toy environment starts flat and executes one simulated buy action.
    cash = opening_cash - price_minor * quantity
    position = quantity
    return {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": "SYNTH-RL-01",
            "mode": "CASH_LONG_ONLY",
            "currency": "USD",
            "currency_exponent": 2,
            "rounding": "ROUND_HALF_EVEN",
            "opening_cash_minor": opening_cash,
            "opening_positions": {},
        },
        "coverage": {"complete": True, "snapshot_policy": "after_each_financial_event"},
        "events": [
            {
                "seq": 1, "event_id": "e1", "type": "ORDER_ACCEPTED", "order_id": "o1",
                "side": "BUY", "instrument": "ABC", "qty": str(quantity),
            },
            {
                "seq": 2, "event_id": "e2", "type": "FILL", "fill_id": "f1", "order_id": "o1",
                "qty": str(quantity), "price": f"{price_minor // 100}.{price_minor % 100:02d}",
            },
            {
                "seq": 3, "event_id": "e3", "type": "ACCOUNT_SNAPSHOT", "cash_minor": cash,
                "positions": {"ABC": str(position)}, "source_kind": "exporter_normalized",
            },
        ],
    }


if __name__ == "__main__":
    print(json.dumps(synthetic_episode(), indent=2))
