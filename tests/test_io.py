"""Acceptance tests for raw local input and event integrity."""

import hashlib
import json

import pytest

from cashinvariant.io import MAX_EVENTS, MAX_INPUT_BYTES, InvalidInputError, load_stream


def make_stream(events=()):
    return {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": " synthetic ", "mode": "CASH_LONG_ONLY", "currency": "USD",
            "currency_exponent": 2, "rounding": "ROUND_HALF_EVEN",
            "opening_cash_minor": 500, "opening_positions": {"€": "0.000"},
        },
        "coverage": {"complete": False, "snapshot_policy": "none"},
        "events": list(events),
    }


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def rejected_order(seq, event_id):
    return {"seq": seq, "event_id": event_id, "type": "ORDER_REJECTED", "order_id": "o"}


def fill(**fields):
    return {
        "seq": 1, "event_id": "e1", "type": "FILL", "fill_id": "f",
        "order_id": "o", "qty": "1.00", "price": "0.05", **fields,
    }


@pytest.mark.parametrize("use_path", [False, True])
def test_load_preserves_values_and_hashes_raw_bytes(tmp_path, use_path):
    document = make_stream([fill(), rejected_order(8, " e1 ")])
    raw = b" \r\n" + encode(document) + b"\n"
    path = tmp_path / "events.json"
    path.write_bytes(raw)

    stream = load_stream(path if use_path else raw)

    assert stream.input_sha256 == hashlib.sha256(raw).hexdigest()
    assert stream.input_sha256 != load_stream(encode(document)).input_sha256
    assert stream.model_dump(exclude_unset=True) == document


@pytest.mark.parametrize(("raw", "code"), [
    (b"\xff", "INVALID_UTF8"),
    (b"\xef\xbb\xbf{}", "INVALID_JSON"),
    (b'{"schema":', "INVALID_JSON"),
    (b"{} {}", "INVALID_JSON"),
    (b"[" * 10_000 + b"]" * 10_000, "INVALID_JSON"),
    (b'{"a":{"x":1,"x":2}}', "DUPLICATE_JSON_KEY"),
    (b'{"a":' + b"9" * 5000 + b"}", "INVALID_NUMBER"),
    (b'{"a":NaN}', "INVALID_NUMBER"),
    (b'{"a":Infinity}', "INVALID_NUMBER"),
    (b'{"a":-Infinity}', "INVALID_NUMBER"),
    (b"[]", "SCHEMA_VALIDATION_ERROR"),
    (encode(make_stream([fill(price=2.0)])), "INVALID_NUMBER"),
    (encode(make_stream([fill(qty=2.0)])), "INVALID_NUMBER"),
    (encode(make_stream([fill(qty=" 1.0")])), "SCHEMA_VALIDATION_ERROR"),
    (encode(make_stream([fill(type="UNKNOWN")])), "UNKNOWN_EVENT_TYPE"),
    (encode(make_stream([rejected_order(1, "a"), rejected_order(3, "a")])), "DUPLICATE_EVENT_ID"),
    (encode(make_stream([rejected_order(3, "a"), rejected_order(3, "b")])), "NON_INCREASING_SEQ"),
    (encode(make_stream([rejected_order(3, "a"), rejected_order(1, "b")])), "NON_INCREASING_SEQ"),
])
def test_rejects_invalid_raw_input(raw, code):
    with pytest.raises(InvalidInputError) as failure:
        load_stream(raw)

    assert failure.value.status == "INVALID_INPUT"
    assert failure.value.code == code
    assert failure.value.input_sha256 == hashlib.sha256(raw).hexdigest()


@pytest.mark.parametrize("money_token", [b"500.0", b"5e2", b'"500"', b"true"])
def test_rejects_invalid_minor_unit_tokens(money_token):
    raw = encode(make_stream()).replace(b'"opening_cash_minor":500', b'"opening_cash_minor":' + money_token)

    with pytest.raises(InvalidInputError) as failure:
        load_stream(raw)

    assert failure.value.code == (
        "SCHEMA_VALIDATION_ERROR" if money_token in {b'"500"', b"true"} else "INVALID_NUMBER"
    )


@pytest.mark.parametrize("use_path", [False, True])
def test_byte_limit_accepts_boundary_and_rejects_larger_input(tmp_path, use_path):
    document = encode(make_stream())
    at_limit = document.ljust(MAX_INPUT_BYTES, b" ")
    path = tmp_path / "events.json"

    path.write_bytes(at_limit)
    assert load_stream(path if use_path else at_limit).events == []

    too_large = at_limit + b" "
    path.write_bytes(too_large)
    with pytest.raises(InvalidInputError) as failure:
        load_stream(path if use_path else too_large)
    assert failure.value.code == "INPUT_TOO_LARGE"


def test_event_limit_accepts_boundary_and_rejects_larger_input():
    events = [rejected_order(seq, f"e{seq}") for seq in range(MAX_EVENTS)]
    raw = encode(make_stream(events))
    assert len(load_stream(raw).events) == MAX_EVENTS

    events.append(rejected_order(MAX_EVENTS, "overflow"))
    with pytest.raises(InvalidInputError) as failure:
        load_stream(encode(make_stream(events)))

    assert failure.value.code == "TOO_MANY_EVENTS"


def test_reports_file_read_error(tmp_path):
    with pytest.raises(InvalidInputError) as failure:
        load_stream(tmp_path / "missing.json")

    assert failure.value.code == "INPUT_READ_ERROR"
    assert failure.value.input_sha256 is None
