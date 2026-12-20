"""Check the ten ledger invariants and construct cash-flow control entries."""

from dataclasses import dataclass
from decimal import Decimal
import re
from typing import Literal, Sequence, get_args

from .ledger import FINANCIAL_TYPES, TraceStep
from .schema import (
    AccountHeader, AccountSnapshot, CashAdjustment, Coverage, Event, EventBase,
    EventStream, Fee, Fill, InvariantId, OrderAccepted, OrderCancelled,
    OrderEvent, OrderExpired, OrderRejected, ReportReason, Violation,
    ViolationCode,
)

_CURRENCY_PATTERN = re.compile(r"[A-Z]{3}")
_DECIMAL_PATTERN = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
# QuantityString / PriceString from schema.py, anchored by fullmatch below.
_QUANTITY_PATTERN = re.compile(r"(?=[0-9.]*[1-9])[0-9]+(?:\.[0-9]+)?")
_PRICE_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_SNAPSHOT_KINDS = ("engine_reported", "engine_calculated", "exporter_normalized")
_ROUNDINGS = ("ROUND_HALF_EVEN", "ROUND_HALF_UP")
_POLICIES = ("after_each_financial_event", "end_of_stream", "none")
_ADJUSTMENT_KINDS = ("DEPOSIT", "WITHDRAWAL", "OTHER")


def seq_label(seq: object) -> str:
    """Render a sequence for a message without stringifying an unbounded int."""
    if type(seq) is int:
        if abs(seq) <= 10**30:
            return str(seq)
        return f"<seq beyond 10^30 ({abs(seq).bit_length()} bits)>"
    return "<invalid seq>"


def id_label(event_id: object) -> str:
    """Render an identifier for a message, clipped to a bounded length."""
    if isinstance(event_id, str):
        return event_id if len(event_id) <= 64 else event_id[:61] + "..."
    return "<invalid id>"


def _is_identifier(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _is_quantity(value: object) -> bool:
    return isinstance(value, str) and _QUANTITY_PATTERN.fullmatch(value) is not None


def _is_price(value: object) -> bool:
    return isinstance(value, str) and _PRICE_PATTERN.fullmatch(value) is not None


def _valid_positions(value: object) -> bool:
    return isinstance(value, dict) and all(
        _is_identifier(instrument)
        and isinstance(qty, str)
        and _DECIMAL_PATTERN.fullmatch(qty) is not None
        for instrument, qty in value.items()
    )


def structural_reason(stream: EventStream) -> ReportReason | None:
    """Reject programmatic streams that violate the v1 field contract.

    Streams built through the schema models always pass; this mirrors
    every field constraint in schema.py by hand so the in-process API
    enforces the same contract as the JSON loader against values
    injected past model validation (for example via
    ``model_copy(update=...)``), without re-validating the whole stream
    through Pydantic on the hot path (ADR-004). The per-event ``type``
    literal is the one constraint enforced elsewhere: identity_error
    rejects a mismatched type as UNKNOWN_EVENT_TYPE, matching the
    loader. Magnitude bounds are checked separately by the caller.

    Total by construction (R2-01): every attribute is read through
    ``getattr`` with a default, so a stream assembled with
    ``model_construct`` and missing fields (no ``events``, an event
    without ``kind``, a header without ``currency_exponent``) yields a
    structured rejection instead of raising AttributeError.
    """
    def reject(detail: str) -> ReportReason:
        return ReportReason(
            code="SCHEMA_VALIDATION_ERROR",
            message=f"Stream violates the v1 field contract: {detail}",
        )

    if not isinstance(stream, EventStream):
        return reject("stream is not an EventStream")
    if getattr(stream, "schema_version", None) != "cashinvariant.events/v1":
        return reject("schema is not cashinvariant.events/v1")
    account = getattr(stream, "account", None)
    coverage = getattr(stream, "coverage", None)
    events = getattr(stream, "events", None)
    if not isinstance(account, AccountHeader) or not isinstance(coverage, Coverage):
        return reject("account or coverage is not a schema model")
    if not isinstance(events, list):
        return reject("events is not a list")
    if not _is_identifier(getattr(account, "account_id", None)):
        return reject("account_id is not a nonempty string")
    if getattr(account, "mode", None) != "CASH_LONG_ONLY":
        return reject("mode is not CASH_LONG_ONLY")
    currency = getattr(account, "currency", None)
    if not isinstance(currency, str) or _CURRENCY_PATTERN.fullmatch(currency) is None:
        return reject("currency is not a three-letter code")
    exponent = getattr(account, "currency_exponent", None)
    if type(exponent) is not int or not 0 <= exponent <= 18:
        return reject("currency_exponent is not an integer in 0..18")
    if getattr(account, "rounding", None) not in _ROUNDINGS:
        return reject("rounding is not a supported mode")
    if type(getattr(account, "opening_cash_minor", None)) is not int:
        return reject("opening_cash_minor is not an integer")
    if not _valid_positions(getattr(account, "opening_positions", None)):
        return reject("opening_positions is not a map of decimal strings")
    if type(getattr(coverage, "complete", None)) is not bool or getattr(coverage, "snapshot_policy", None) not in _POLICIES:
        return reject("coverage is not a supported policy declaration")
    for event in events:
        if not isinstance(event, EventBase):
            return reject("an event is not a schema event")
        event_id = getattr(event, "event_id", None)
        if not _is_identifier(event_id):
            return reject("an event has no nonempty string event_id")
        if type(getattr(event, "seq", None)) is not int:
            return reject(f"event {id_label(event_id)} has a non-integer seq")
        if isinstance(event, OrderEvent) and not _is_identifier(getattr(event, "order_id", None)):
            return reject(f"event {id_label(event_id)} has no nonempty string order_id")
        if isinstance(event, OrderAccepted):
            if getattr(event, "side", None) not in ("BUY", "SELL") or not _is_identifier(getattr(event, "instrument", None)):
                return reject(f"event {id_label(event_id)} has an unsupported side or instrument")
            if not _is_quantity(getattr(event, "qty", None)):
                return reject(f"event {id_label(event_id)} has a qty outside the v1 quantity contract")
        elif isinstance(event, Fill):
            if not _is_identifier(getattr(event, "fill_id", None)):
                return reject(f"event {id_label(event_id)} has no nonempty string fill_id")
            if not _is_quantity(getattr(event, "qty", None)) or not _is_price(getattr(event, "price", None)):
                return reject(f"event {id_label(event_id)} has a qty or price outside the v1 contract")
        elif isinstance(event, Fee):
            if not _is_identifier(getattr(event, "fee_id", None)) or not _is_identifier(getattr(event, "fill_id", None)):
                return reject(f"event {id_label(event_id)} has an invalid fee or fill id")
            if type(getattr(event, "amount_minor", None)) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer amount_minor")
            fee_currency = getattr(event, "currency", None)
            if not isinstance(fee_currency, str) or _CURRENCY_PATTERN.fullmatch(fee_currency) is None:
                return reject(f"event {id_label(event_id)} has an invalid currency")
        elif isinstance(event, CashAdjustment):
            if not _is_identifier(getattr(event, "adjustment_id", None)):
                return reject(f"event {id_label(event_id)} has no nonempty string adjustment_id")
            amount = getattr(event, "amount_minor", None)
            if type(amount) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer amount_minor")
            kind = getattr(event, "kind", None)
            if kind not in _ADJUSTMENT_KINDS:
                return reject(f"event {id_label(event_id)} has an unsupported adjustment kind")
            if kind == "DEPOSIT" and amount <= 0:
                return reject(f"event {id_label(event_id)} is a DEPOSIT without a positive amount_minor")
            if kind == "WITHDRAWAL" and amount >= 0:
                return reject(f"event {id_label(event_id)} is a WITHDRAWAL without a negative amount_minor")
        elif isinstance(event, AccountSnapshot):
            if type(getattr(event, "cash_minor", None)) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer cash_minor")
            fees_total = getattr(event, "fees_total_minor", None)
            if fees_total is not None and type(fees_total) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer fees_total_minor")
            if not _valid_positions(getattr(event, "positions", None)):
                return reject(f"event {id_label(event_id)} has invalid positions")
            if getattr(event, "source_kind", None) not in _SNAPSHOT_KINDS:
                return reject(f"event {id_label(event_id)} has an unsupported source_kind")
    return None


CODES: dict[InvariantId, ViolationCode] = {
    "INV-01": "EVENT_IDENTITY_OR_ORDER",
    "INV-02": "INVALID_ORDER_REFERENCE",
    "INV-03": "OVERFILL",
    "INV-04": "CASH_MISMATCH",
    "INV-05": "POSITION_MISMATCH",
    "INV-06": "CASH_LIMIT_BREACH",
    "INV-07": "POSITION_LIMIT_BREACH",
    "INV-08": "INVALID_FEE_ASSOCIATION",
    "INV-09": "UNBALANCED_ENTRY",
    "INV-10": "SNAPSHOT_COVERAGE_GAP",
}
EVENT_CLASSES = {
    get_args(model.model_fields["type"].annotation)[0]: model
    for model in get_args(get_args(Event)[0])
}


@dataclass(frozen=True, slots=True)
class ControlEntry:
    seq: int
    event_id: str
    debit_account: str
    credit_account: str
    debit_minor: int
    credit_minor: int


@dataclass(frozen=True, slots=True)
class InvariantResult:
    invariant_id: InvariantId
    status: Literal["PASS", "FAIL", "INCOMPLETE", "NOT_EVALUATED"]
    first_violation: Violation | None = None
    trigger_count: int = 0
    first_seq: int | None = None


@dataclass(slots=True)
class InvariantEvaluation:
    results: list[InvariantResult]
    control_entries: list[ControlEntry]
    coverage_reason: ReportReason | None = None
    coverage_seq: int | None = None


def _violation(invariant_id: InvariantId, event: EventBase | ControlEntry, related=None, code: ViolationCode | None = None, **details) -> Violation:
    return Violation(
        seq=event.seq, event_id=event.event_id, invariant_id=invariant_id,
        code=CODES[invariant_id] if code is None else code,
        related_event_ids=[event.event_id] if related is None else related,
        **details,
    )


def identity_error(stream: EventStream) -> tuple[Violation, ReportReason] | None:
    """Check supplied ordering and identity before any stateful replay."""
    seen: set[str] = set()
    seen_orders: set[str] = set()
    seen_fills: set[str] = set()
    seen_adjustments: set[str] = set()
    previous = None
    for event in stream.events:
        event_type = getattr(event, "type", None)
        if not isinstance(event_type, str) or EVENT_CLASSES.get(event_type) is not type(event):
            code, message = "UNKNOWN_EVENT_TYPE", "Unsupported event type"
        elif event.event_id in seen:
            code, message = "DUPLICATE_EVENT_ID", "Duplicate event ID"
        elif previous is not None and event.seq <= previous:
            code, message = "NON_INCREASING_SEQ", "Event sequence did not increase"
        elif isinstance(event, OrderAccepted) and event.order_id in seen_orders:
            code, message = "DUPLICATE_ORDER_ID", "Repeated ORDER_ACCEPTED for order ID"
        elif isinstance(event, Fill) and event.fill_id in seen_fills:
            code, message = "DUPLICATE_FILL_ID", "Duplicate fill ID"
        elif isinstance(event, CashAdjustment) and event.adjustment_id in seen_adjustments:
            code, message = "DUPLICATE_ADJUSTMENT_ID", "Duplicate adjustment ID"
        else:
            seen.add(event.event_id)
            if isinstance(event, (OrderAccepted, OrderRejected, OrderCancelled, OrderExpired, Fill)):
                seen_orders.add(event.order_id)
            if isinstance(event, Fill):
                seen_fills.add(event.fill_id)
            if isinstance(event, CashAdjustment):
                seen_adjustments.add(event.adjustment_id)
            previous = event.seq
            continue
        return _violation("INV-01", event), ReportReason(
            code=code, message=f"{message} at seq {seq_label(event.seq)}"
        )
    return None


def control_entries(stream: EventStream, trace: Sequence[TraceStep]) -> list[ControlEntry]:
    entries = []
    for event, step in zip(stream.events, trace, strict=True):
        if isinstance(event, Fill) and step.fill.notional_minor is not None:
            debit, credit = "TRADE_CLEARING", "CASH"
            amount = step.fill.notional_minor
            if step.order_before.side == "SELL":
                debit, credit = credit, debit
        elif isinstance(event, Fee):
            debit, credit, amount = "FEE_EXPENSE", "CASH", event.amount_minor
        elif isinstance(event, CashAdjustment):
            debit, credit, amount = "CASH", "EXTERNAL_FUNDING", event.amount_minor
        else:
            continue
        if amount < 0:
            debit, credit, amount = credit, debit, -amount
        entries.append(ControlEntry(event.seq, event.event_id, debit, credit, amount, amount))
    return entries


def position_strings(positions: dict[str, Decimal]) -> dict[str, str]:
    return {instrument: format(qty, "f") for instrument, qty in positions.items()}


def positions_match(expected: dict[str, Decimal], observed: dict[str, str]) -> bool:
    """An omitted instrument and an explicitly flat instrument are equivalent."""
    return (
        {name: qty for name, qty in expected.items() if qty}
        == {name: qty for name, text in observed.items() if (qty := Decimal(text))}
    )


def _coverage_reason(stream: EventStream) -> tuple[ReportReason | None, int | None]:
    """Return the INV-10 coverage gap, if any, and the first uncovered seq."""
    if not stream.coverage.complete:
        return ReportReason(code="STREAM_DECLARED_INCOMPLETE", message="Coverage declares a partial stream"), None

    policy = stream.coverage.snapshot_policy
    events = stream.events
    if policy == "none":
        # ADR-002: PASS requires a snapshot at or after the last financial event.
        last_financial = last_snapshot = None
        for index, event in enumerate(events):
            if isinstance(event, FINANCIAL_TYPES):
                last_financial = index
            elif isinstance(event, AccountSnapshot):
                last_snapshot = index
        if last_snapshot is None:
            seq = events[last_financial].seq if last_financial is not None else None
            return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message="Stream contains no account snapshot"), seq
        if last_financial is not None and last_snapshot < last_financial:
            event = events[last_financial]
            return ReportReason(
                code="SNAPSHOT_COVERAGE_GAP",
                message=(
                    f"Missing snapshot at or after last financial event "
                    f"{id_label(event.event_id)} at seq {seq_label(event.seq)}"
                ),
            ), event.seq
        return None, None

    if policy == "end_of_stream" and events and isinstance(events[-1], AccountSnapshot):
        return None, None

    pending = None
    has_snapshot = False
    for event in events:
        if isinstance(event, AccountSnapshot):
            pending = None
            has_snapshot = True
        elif policy == "after_each_financial_event" and isinstance(event, FINANCIAL_TYPES):
            if pending is not None:
                break
            pending = event
    last_financial_seq = next(
        (event.seq for event in reversed(events) if isinstance(event, FINANCIAL_TYPES)), None
    )
    if pending is not None:
        message = (
            f"Missing snapshot after financial event {id_label(pending.event_id)} "
            f"at seq {seq_label(pending.seq)}"
        )
        return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message=message), pending.seq
    if not has_snapshot:
        return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message="Stream contains no account snapshot"), last_financial_seq
    if policy == "end_of_stream" and not isinstance(events[-1], AccountSnapshot):
        seq = last_financial_seq if last_financial_seq is not None else events[-1].seq
        return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message="Stream must end with an account snapshot"), seq
    return None, None


def unavailable_results(violation: Violation | None = None) -> list[InvariantResult]:
    return [
        InvariantResult(invariant_id, "FAIL", violation, trigger_count=1, first_seq=violation.seq)
        if violation is not None and invariant_id == violation.invariant_id
        else InvariantResult(invariant_id, "NOT_EVALUATED")
        for invariant_id in CODES
    ]


def evaluate_invariants(stream: EventStream, trace: Sequence[TraceStep]) -> InvariantEvaluation:
    if structural_reason(stream) is not None:
        return InvariantEvaluation(unavailable_results(), [])
    identity = identity_error(stream)
    if identity is not None:
        return InvariantEvaluation(unavailable_results(identity[0]), [])
    return _evaluate_invariants(stream, trace)


def _evaluate_invariants(stream: EventStream, trace: Sequence[TraceStep]) -> InvariantEvaluation:
    """Evaluate an identity-checked stream and its replay trace."""
    currency = stream.account.currency
    failures: dict[InvariantId, Violation] = {}
    counts: dict[InvariantId, int] = dict.fromkeys(CODES, 0)
    order_events: dict[str, list[str]] = {}
    fill_events: dict[str, str] = {}
    fee_events: dict[str, str] = {}
    financial_ids: list[str] = []
    previous_positions = None

    def record(invariant_id: InvariantId, violation: Violation) -> None:
        counts[invariant_id] += 1
        failures.setdefault(invariant_id, violation)

    for event, step in zip(stream.events, trace, strict=True):
        related = [event.event_id]
        if isinstance(event, FINANCIAL_TYPES):
            financial_ids.append(event.event_id)
        if isinstance(event, OrderAccepted):
            order_events[event.order_id] = related
        elif isinstance(event, (OrderRejected, OrderCancelled, OrderExpired, Fill)):
            related = order_events.setdefault(event.order_id, [])
            related.append(event.event_id)

        if isinstance(event, Fill):
            before, after = step.order_before, step.order_after
            if (
                before is None or before.accepted_qty is None
                or before.status in {"REJECTED", "CANCELLED", "EXPIRED"}
            ):
                record("INV-02", _violation("INV-02", event, related.copy()))
            if after is not None and after.accepted_qty is not None and after.filled_qty > after.accepted_qty:
                record("INV-03", _violation(
                    "INV-03", event, related.copy(), expected_qty=format(after.accepted_qty, "f"),
                    observed_qty=format(after.filled_qty, "f"),
                ))
            fill_events[event.fill_id] = event.event_id
        elif isinstance(event, Fee):
            previous_fee = fee_events.get(event.fee_id)
            fill_event = fill_events.get(event.fill_id)
            related = [event_id for event_id in (fill_event, previous_fee, event.event_id) if event_id is not None]
            if fill_event is None or previous_fee is not None or event.currency != currency:
                record("INV-08", _violation("INV-08", event, related, currency=currency))
            fee_events.setdefault(event.fee_id, event.event_id)
        elif isinstance(event, AccountSnapshot):
            if event.cash_minor != step.cash_minor:
                record("INV-04", _violation(
                    "INV-04", event, expected_cash_minor=step.cash_minor,
                    observed_cash_minor=event.cash_minor, currency=currency,
                ))
            if not positions_match(step.positions, event.positions):
                record("INV-05", _violation(
                    "INV-05", event, expected_positions=position_strings(step.positions),
                    observed_positions=event.positions,
                ))
            # ADR-001: a supplied cumulative fee total that contradicts the
            # shadow ledger is an INV-08 failure, not a passing observation.
            if event.fees_total_minor is not None and event.fees_total_minor != step.fees_total_minor:
                record("INV-08", _violation(
                    "INV-08", event, [*financial_ids, event.event_id], code="FEE_TOTAL_MISMATCH",
                    expected_fees_total_minor=step.fees_total_minor,
                    observed_fees_total_minor=event.fees_total_minor, currency=currency,
                ))
            if (
                event.cash_minor == step.cash_minor
                and positions_match(step.positions, event.positions)
                and (event.fees_total_minor is None or event.fees_total_minor == step.fees_total_minor)
            ):
                financial_ids.clear()

        if step.cash_delta_minor and step.cash_minor < 0:
            record("INV-06", _violation(
                "INV-06", event, related.copy(), expected_cash_minor=step.cash_minor, currency=currency,
            ))
        # Replay reuses each positions dict until the next position update.
        if step.positions is not previous_positions:
            previous_positions = step.positions
            if any(qty < 0 for qty in step.positions.values()):
                record("INV-07", _violation(
                    "INV-07", event, related.copy(), expected_positions=position_strings(step.positions),
                ))

    entries = control_entries(stream, trace)
    for entry in entries:
        if entry.debit_minor != entry.credit_minor:
            record("INV-09", _violation("INV-09", entry))

    coverage, coverage_seq = _coverage_reason(stream)
    if coverage is not None:
        counts["INV-10"] = 1
    results = []
    for invariant_id in CODES:
        if invariant_id in failures:
            violation = failures[invariant_id]
            results.append(InvariantResult(
                invariant_id, "FAIL", violation, trigger_count=counts[invariant_id], first_seq=violation.seq,
            ))
        elif invariant_id == "INV-10" and coverage is not None:
            results.append(InvariantResult(
                invariant_id, "INCOMPLETE", trigger_count=counts[invariant_id], first_seq=coverage_seq,
            ))
        else:
            results.append(InvariantResult(invariant_id, "PASS", trigger_count=counts[invariant_id]))
    return InvariantEvaluation(results, entries, coverage, coverage_seq)
