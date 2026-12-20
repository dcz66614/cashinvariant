import json
from decimal import Decimal

from hypothesis import given, settings, strategies as st

from cashinvariant import validate_stream
from cashinvariant.io import load_stream
from cashinvariant.ledger import replay
from oracle.reference_ledger import replay as reference_replay


INSTRUMENTS = ("ABC", "XYZ")
FINANCIAL_EVENTS = {"FILL", "FEE", "CASH_ADJUSTMENT"}


def decimal_text(units, places):
    scale = 10 ** places
    return f"{units // scale}.{units % scale:0{places}d}"


@st.composite
def valid_streams(draw):
    policy = draw(st.sampled_from(("after_each_financial_event", "end_of_stream")))
    events = []
    source = {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": "SYNTH-PROPERTY",
            "mode": "CASH_LONG_ONLY",
            "currency": "USD",
            "currency_exponent": 2,
            "rounding": draw(st.sampled_from(("ROUND_HALF_EVEN", "ROUND_HALF_UP"))),
            # Covers the maximum purchase, charges and withdrawal in these bounds.
            "opening_cash_minor": draw(st.integers(100_000, 200_000)),
            "opening_positions": {
                symbol: decimal_text(draw(st.integers(0, 60)), 1)
                for symbol in INSTRUMENTS
            },
        },
        "coverage": {"complete": True, "snapshot_policy": policy},
        "events": events,
    }

    def append(event_type, **fields):
        seq = len(events) + 1
        events.append({"seq": seq, "event_id": f"e{seq}", "type": event_type, **fields})
        if policy == "after_each_financial_event" and event_type in FINANCIAL_EVENTS:
            add_snapshot()

    def add_snapshot():
        state = reference_replay(source)
        append(
            "ACCOUNT_SNAPSHOT", cash_minor=state.cash_minor,
            positions={symbol: format(qty, "f") for symbol, qty in state.positions.items()},
            fees_total_minor=state.fees_total_minor, source_kind="engine_reported",
        )

    for order_index in range(draw(st.integers(1, 4))):
        if draw(st.booleans()):
            amount = draw(st.integers(1, 500)) * draw(st.sampled_from((-1, 1)))
            append(
                "CASH_ADJUSTMENT", adjustment_id=f"a{order_index}", amount_minor=amount,
                kind="DEPOSIT" if amount > 0 else "WITHDRAWAL",
            )

        instrument = draw(st.sampled_from(INSTRUMENTS))
        available = int(reference_replay(source).positions[instrument] * 10)
        side = draw(st.sampled_from(("BUY", "SELL"))) if available else "BUY"
        max_units = min(60, available) if side == "SELL" else 60
        order_units = draw(st.integers(1, max_units))
        order_id = f"o{order_index}"
        append(
            "ORDER_ACCEPTED", order_id=order_id, side=side,
            instrument=instrument, qty=decimal_text(order_units, 1),
        )

        remaining = order_units
        for fill_index in range(draw(st.integers(1, min(3, order_units)))):
            units = draw(st.integers(1, remaining))
            remaining -= units
            fill_id = f"f{order_index}-{fill_index}"
            price = decimal_text(draw(st.integers(0, 20_000)), 3)
            append("FILL", fill_id=fill_id, order_id=order_id, qty=decimal_text(units, 1), price=price)
            if draw(st.booleans()):
                append(
                    "FEE", fee_id=f"fee-{fill_id}", fill_id=fill_id,
                    amount_minor=draw(st.integers(-50, 50)), currency="USD",
                )
            if remaining == 0:
                break
        if remaining and draw(st.booleans()):
            append("ORDER_CANCELLED", order_id=order_id)

    if policy == "end_of_stream":
        add_snapshot()
    return source


@settings(max_examples=1000, derandomize=True)
@given(source=valid_streams())
def test_valid_stream_matches_oracle_at_every_event(source):
    stream = load_stream(json.dumps(source).encode())
    report = validate_stream(stream)
    assert report.status == "PASS", report
    assert report.first_state_mismatch is None

    production = replay(stream)
    cumulative_fills = {}
    for index, (event, step, row) in enumerate(
        zip(stream.events, production.trace, report.trace_summary, strict=True), start=1
    ):
        expected = reference_replay({**source, "events": source["events"][:index]})
        assert (step.seq, step.event_id) == (row.seq, row.event_id) == (event.seq, event.event_id)
        assert step.cash_minor == row.expected_cash_minor == expected.cash_minor
        assert step.positions == {
            symbol: Decimal(qty) for symbol, qty in row.expected_positions.items()
        } == expected.positions
        assert step.fees_total_minor == row.expected_fees_total_minor == expected.fees_total_minor
        if step.order_after is not None:
            cumulative_fills[event.order_id] = step.order_after.filled_qty
        assert cumulative_fills == expected.filled_qty_by_order

    assert {
        order_id: order.filled_qty for order_id, order in production.state.orders.items()
    } == cumulative_fills


@settings(max_examples=1000, derandomize=True)
@given(source=valid_streams(), data=st.data())
def test_missing_required_snapshot_fails_closed(source, data):
    original = validate_stream(load_stream(json.dumps(source).encode()))
    assert original.status == "PASS", original
    snapshot_seqs = [event["seq"] for event in source["events"] if event["type"] == "ACCOUNT_SNAPSHOT"]
    missing_seq = data.draw(st.sampled_from(snapshot_seqs), label="missing snapshot seq")
    incomplete = {**source, "events": [event for event in source["events"] if event["seq"] != missing_seq]}

    report = validate_stream(load_stream(json.dumps(incomplete).encode()))
    assert report.status == "INCOMPLETE", report
    assert report.reason.code == "SNAPSHOT_COVERAGE_GAP"
    assert report.first_violation is None
