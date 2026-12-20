"""Regression tests for final-review R2 findings (FIX-P052-09).

R2-01: the programmatic entry still raised instead of returning a
report for streams assembled with ``model_construct`` and missing
fields (no ``events``, an event without ``kind``, a header without
``currency_exponent``), and a malformed ``input_sha256`` argument
made report construction raise ValidationError. Amendment 1.0.1
item 3 / ADR-003 promise a structured report for any constructible
``EventStream``; these tests pin that totality, including date-like
strings injected into typed fields with and without a snapshot.

R1-04 residual (reason-code mapping): Amendment item 4 promised
``NUMERIC_RANGE_EXCEEDED`` for every out-of-domain numeric input.
The verified mapping, pinned here on both entries, is: schema-domain
violations (``currency_exponent`` outside 0..18, type/pattern/enum
violations) take ``SCHEMA_VALIDATION_ERROR``; magnitude bounds on
schema-valid values (amounts, sequences, notionals and computed
totals beyond 10^30 minor units) take ``NUMERIC_RANGE_EXCEEDED``.
The boundary is inclusive: exactly 10^30 is legal and evaluated.
"""

import json
from pathlib import Path

import pytest

from cashinvariant import validate_stream
from cashinvariant.io import InvalidInputError, load_stream
from cashinvariant.report import serialize_report
from cashinvariant.schema import (
    AccountHeader, AccountSnapshot, CashAdjustment, Coverage, EventStream,
    Fill, OrderAccepted,
)

ROOT = Path(__file__).resolve().parents[1]
CI_A = ROOT / "examples" / "fixtures" / "CI-A-valid-buy.json"
BOUND = 10**30


def fresh_stream() -> EventStream:
    return load_stream(CI_A.read_bytes())


def assert_invalid(report, code: str) -> None:
    assert report.status == "INVALID_INPUT"
    assert report.reason is not None
    assert report.reason.code == code
    # The report must serialize: a returned report that cannot be
    # written is a no-report failure by another name.
    json.loads(serialize_report(report))


def with_events(stream: EventStream, events: list) -> EventStream:
    return stream.model_copy(update={"events": events})


# ---------------------------------------------------------------------------
# R2-01: model_construct totality
# ---------------------------------------------------------------------------

def test_stream_missing_events_returns_report():
    base = fresh_stream()
    stream = EventStream.model_construct(
        schema_version="cashinvariant.events/v1",
        account=base.account, coverage=base.coverage,
    )
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_stream_missing_account_returns_report():
    stream = EventStream.model_construct(
        schema_version="cashinvariant.events/v1",
        coverage=Coverage(complete=True, snapshot_policy="none"), events=[],
    )
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_adjustment_missing_kind_returns_report():
    stream = with_events(fresh_stream(), [CashAdjustment.model_construct(
        type="CASH_ADJUSTMENT", seq=1, event_id="e1",
        adjustment_id="a1", amount_minor=100,
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_header_missing_currency_exponent_returns_report():
    stream = fresh_stream().model_copy(update={"account": AccountHeader.model_construct(
        account_id="a", mode="CASH_LONG_ONLY", currency="USD",
        rounding="ROUND_HALF_EVEN", opening_cash_minor=0, opening_positions={},
    )})
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_snapshot_missing_source_kind_returns_report():
    stream = with_events(fresh_stream(), [AccountSnapshot.model_construct(
        type="ACCOUNT_SNAPSHOT", seq=1, event_id="e1", cash_minor=0, positions={},
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_event_missing_event_id_returns_report():
    stream = with_events(fresh_stream(), [Fill.model_construct(
        type="FILL", seq=1, order_id="o1", fill_id="f1", qty="1", price="1",
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_event_missing_seq_returns_report():
    stream = with_events(fresh_stream(), [Fill.model_construct(
        type="FILL", event_id="e1", order_id="o1", fill_id="f1", qty="1", price="1",
    )])
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


def test_malformed_input_sha256_argument_does_not_raise():
    report = validate_stream(fresh_stream(), input_sha256="not-a-hash")
    assert report.status == "PASS"
    assert report.input_sha256 is not None and len(report.input_sha256) == 64
    json.loads(serialize_report(report))


def test_non_stream_inputs_return_reports():
    for bad in (None, 42, "stream", {"events": []}):
        assert_invalid(validate_stream(bad), "SCHEMA_VALIDATION_ERROR")


# ---------------------------------------------------------------------------
# R2-01: date-like strings in typed fields, with and without a snapshot
# ---------------------------------------------------------------------------

DATE = "2026-13-45"  # not a legal date, and not a legal value for any typed field below


def order_with(**update):
    fields = {
        "type": "ORDER_ACCEPTED", "seq": 1, "event_id": "e1", "order_id": "o1",
        "side": "BUY", "instrument": "XYZ", "qty": "10",
    }
    fields.update(update)
    return OrderAccepted.model_construct(**fields)


def snapshot_event(seq: int = 9):
    return AccountSnapshot.model_construct(
        type="ACCOUNT_SNAPSHOT", seq=seq, event_id="snap", cash_minor=100000,
        positions={}, source_kind="engine_reported",
    )


@pytest.mark.parametrize("with_snapshot", [False, True], ids=["no-snapshot", "with-snapshot"])
@pytest.mark.parametrize("update", [
    {"seq": DATE},
    {"qty": DATE},
    {"side": DATE},
], ids=["seq", "qty", "side"])
def test_date_string_in_order_fields_returns_report(update, with_snapshot):
    events = [order_with(**update)]
    if with_snapshot:
        events.append(snapshot_event())
    assert_invalid(validate_stream(with_events(fresh_stream(), events)), "SCHEMA_VALIDATION_ERROR")


@pytest.mark.parametrize("with_snapshot", [False, True], ids=["no-snapshot", "with-snapshot"])
def test_date_string_event_type_is_unknown_event_type(with_snapshot):
    # A mismatched type literal keeps loader parity: UNKNOWN_EVENT_TYPE
    # (INV-01), never a silent string comparison and never a raise.
    events = [Fill.model_construct(
        type=DATE, seq=1, event_id="e1", order_id="o1", fill_id="f1", qty="1", price="1",
    )]
    if with_snapshot:
        events.append(snapshot_event())
    report = validate_stream(with_events(fresh_stream(), events))
    assert_invalid(report, "UNKNOWN_EVENT_TYPE")
    assert report.first_violation is not None
    assert report.first_violation.invariant_id == "INV-01"


@pytest.mark.parametrize("with_snapshot", [False, True], ids=["no-snapshot", "with-snapshot"])
def test_date_string_in_snapshot_positions_returns_report(with_snapshot):
    base = fresh_stream()
    bad_snapshot = base.events[2].model_copy(update={"positions": {"XYZ": DATE}})
    events = [base.events[0], base.events[1], bad_snapshot] if with_snapshot else [bad_snapshot]
    assert_invalid(validate_stream(with_events(base, events)), "SCHEMA_VALIDATION_ERROR")


def test_date_string_currency_returns_report():
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"currency": DATE}),
    })
    assert_invalid(validate_stream(stream), "SCHEMA_VALIDATION_ERROR")


# ---------------------------------------------------------------------------
# R1-04 residual: reason-code mapping on both entries
# ---------------------------------------------------------------------------

def json_variant(mutate) -> bytes:
    document = json.loads(CI_A.read_bytes())
    mutate(document)
    return json.dumps(document).encode()


def loader_code(raw: bytes) -> str:
    try:
        stream = load_stream(raw)
    except InvalidInputError as exc:
        return exc.code
    report = validate_stream(stream)
    return report.reason.code if report.reason else report.status


def programmatic_code(stream: EventStream) -> str:
    report = validate_stream(stream)
    return report.reason.code if report.reason else report.status


@pytest.mark.parametrize("exponent", [-19, -1, 19, 100])
def test_exponent_outside_domain_is_schema_error_both_entries(exponent):
    raw = json_variant(lambda d: d["account"].update(currency_exponent=exponent))
    assert loader_code(raw) == "SCHEMA_VALIDATION_ERROR"
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"currency_exponent": exponent}),
    })
    assert programmatic_code(stream) == "SCHEMA_VALIDATION_ERROR"


@pytest.mark.parametrize("mutate,inject", [
    (
        lambda d: d["account"].update(opening_cash_minor=BOUND + 1),
        lambda s: s.model_copy(update={"account": s.account.model_copy(
            update={"opening_cash_minor": BOUND + 1})}),
    ),
    (
        # Single event: with later events present the loader's
        # identity check (NON_INCREASING_SEQ) fires first on the JSON
        # path — the documented loader/programmatic precedence split
        # (ADR-003). The magnitude mapping itself is NUMERIC on both.
        lambda d: d.update(events=[dict(d["events"][0], seq=BOUND + 1)]),
        lambda s: with_events(s, [s.events[0].model_copy(update={"seq": BOUND + 1})]),
    ),
    (
        lambda d: d["events"][2].update(cash_minor=BOUND + 1),
        lambda s: with_events(s, [s.events[2].model_copy(update={"cash_minor": BOUND + 1})]),
    ),
    (
        lambda d: (d["events"][0].update(qty="9" * 31), d["events"][1].update(qty="9" * 31)),
        lambda s: with_events(s, [
            s.events[0].model_copy(update={"qty": "9" * 31}),
            s.events[1].model_copy(update={"qty": "9" * 31}),
        ]),
    ),
    (
        lambda d: d["events"][1].update(price="9" * 31),
        lambda s: with_events(s, [s.events[0], s.events[1].model_copy(update={"price": "9" * 31})]),
    ),
], ids=["opening-cash", "seq", "snapshot-cash", "qty-31-digits", "price-31-digits"])
def test_magnitude_beyond_bound_is_numeric_range_both_entries(mutate, inject):
    assert loader_code(json_variant(mutate)) == "NUMERIC_RANGE_EXCEEDED"
    assert programmatic_code(inject(fresh_stream())) == "NUMERIC_RANGE_EXCEEDED"


def test_accumulation_overflow_is_numeric_range():
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"opening_cash_minor": 6 * 10**29}),
    })
    stream = with_events(stream, [CashAdjustment(
        type="CASH_ADJUSTMENT", seq=1, event_id="e1", adjustment_id="a1",
        amount_minor=6 * 10**29, kind="DEPOSIT",
    )])
    assert_invalid(validate_stream(stream), "NUMERIC_RANGE_EXCEEDED")


def test_bound_is_inclusive_exactly_10_pow_30_is_evaluated():
    # Exactly 10^30 is inside the supported domain: the stream is
    # evaluated (here FAIL on the snapshot mismatch), not rejected
    # for range.
    stream = fresh_stream().model_copy(update={
        "account": fresh_stream().account.model_copy(update={"opening_cash_minor": BOUND}),
    })
    report = validate_stream(stream)
    assert report.status == "FAIL"
    assert report.reason is None


def test_exponent_form_strings_are_schema_errors_both_entries():
    raw = json_variant(lambda d: d["events"][1].update(price="1E2"))
    assert loader_code(raw) == "SCHEMA_VALIDATION_ERROR"
    stream = with_events(fresh_stream(), [
        fresh_stream().events[0],
        fresh_stream().events[1].model_copy(update={"price": "1E2"}),
    ])
    assert programmatic_code(stream) == "SCHEMA_VALIDATION_ERROR"
