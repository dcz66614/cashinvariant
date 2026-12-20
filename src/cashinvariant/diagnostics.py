"""Validate a local event stream and locate the earliest failure and mismatch."""

from decimal import Decimal
from hashlib import sha256
import json
from typing import Sequence

from .invariants import (
    InvariantResult, _evaluate_invariants, id_label, identity_error, position_strings,
    positions_match, seq_label, structural_reason, unavailable_results,
)
from .ledger import FINANCIAL_TYPES, TraceStep, _add_quantity, replay
from .report import AuditReport, AuditTotals, TraceSummaryRow
from .schema import (
    AccountSnapshot, CashAdjustment, EventStream, Fee, Fill, OrderAccepted, OrderEvent,
    ReportReason, SnapshotEvidence, StateMismatch,
)

# Supported magnitude for notionals and cash amounts, in minor units (P1-5).
MAX_MINOR_MAGNITUDE = 10**30

_SNAPSHOT_KINDS = ("engine_reported", "engine_calculated", "exporter_normalized")


def _bound_ints(value):
    """Replace ints too large to stringify with a deterministic marker."""
    if type(value) is int:
        if abs(value).bit_length() > 14000:
            magnitude = abs(value)
            return {"$oversized_int": {
                "sign": -1 if value < 0 else 1,
                "bits": magnitude.bit_length(),
                "sha256": sha256(
                    magnitude.to_bytes((magnitude.bit_length() + 7) // 8, "big")
                ).hexdigest(),
            }}
        return value
    if isinstance(value, dict):
        return {key: _bound_ints(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_bound_ints(item) for item in value]
    return value


def _canonical_digest(stream: EventStream) -> str | None:
    """Digest the canonical JSON form, total for any programmatic stream.

    Ints beyond the supported bound are replaced by a bounded marker so
    serialization cannot hit Python's int-to-string digit limit; streams
    within bounds digest exactly as before. Returns None if the stream
    cannot be serialized at all (structurally corrupted programmatic
    input), which the report schema permits.
    """
    try:
        payload = _bound_ints(stream.model_dump(mode="json", warnings=False))
        canonical = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
    except Exception:
        return None
    return sha256(canonical).hexdigest()


def _numeric_range_reason(stream: EventStream) -> ReportReason | None:
    """Reject magnitudes the report cannot represent, before replay."""
    account = stream.account
    if not 0 <= account.currency_exponent <= 18:
        return ReportReason(
            code="NUMERIC_RANGE_EXCEEDED",
            message="currency_exponent is outside the supported range 0..18",
        )
    if abs(account.opening_cash_minor) > MAX_MINOR_MAGNITUDE:
        return ReportReason(
            code="NUMERIC_RANGE_EXCEEDED", message="Opening cash exceeds the supported magnitude 10^30 minor units",
        )
    for event in stream.events:
        if abs(event.seq) > MAX_MINOR_MAGNITUDE:
            return ReportReason(
                code="NUMERIC_RANGE_EXCEEDED",
                message=f"Event {id_label(event.event_id)} has a sequence beyond the supported magnitude 10^30",
            )
        exceeded = False
        if isinstance(event, (Fee, CashAdjustment)):
            exceeded = exceeded or abs(event.amount_minor) > MAX_MINOR_MAGNITUDE
        elif isinstance(event, AccountSnapshot):
            exceeded = exceeded or abs(event.cash_minor) > MAX_MINOR_MAGNITUDE or (
                event.fees_total_minor is not None and abs(event.fees_total_minor) > MAX_MINOR_MAGNITUDE
            )
        elif isinstance(event, Fill):
            qty, price = Decimal(event.qty), Decimal(event.price)
            # A scaled product of at least 10^31 certainly exceeds the bound;
            # nearer cases are computed exactly and checked after replay.
            exceeded = exceeded or (
                bool(qty and price)
                and qty.adjusted() + price.adjusted() + account.currency_exponent >= 31
            )
        if exceeded:
            return ReportReason(
                code="NUMERIC_RANGE_EXCEEDED",
                message=(
                    f"Event {id_label(event.event_id)} at seq {seq_label(event.seq)} "
                    "exceeds the supported magnitude 10^30 minor units"
                ),
            )
    return None


def _replay_range_reason(trace: Sequence[TraceStep]) -> ReportReason | None:
    """Reject computed notionals or cash magnitudes beyond the bound."""
    for step in trace:
        if (
            abs(step.cash_minor) > MAX_MINOR_MAGNITUDE
            or abs(step.fees_total_minor) > MAX_MINOR_MAGNITUDE
            or (step.fill is not None and step.fill.notional_minor is not None
                and abs(step.fill.notional_minor) > MAX_MINOR_MAGNITUDE)
        ):
            return ReportReason(
                code="NUMERIC_RANGE_EXCEEDED",
                message=(
                    f"Computed amount at seq {seq_label(step.seq)} "
                    "exceeds the supported magnitude 10^30 minor units"
                ),
            )
    return None


def _snapshot_evidence(stream: EventStream) -> SnapshotEvidence:
    """Qualify snapshot provenance (ADR-003, addendum FIX-P052-06).

    Independent external proof requires an engine_reported snapshot at or
    after the last financial event — the snapshot(s) relied on for
    coverage; an engine_reported snapshot that predates later financial
    activity does not prove the state that activity produced.
    engine_calculated and exporter_normalized values are derived. With no
    financial events, any engine_reported snapshot qualifies.
    covering_snapshot_present (FIX-P052-08) records whether any snapshot,
    whatever its source_kind, sits after the last financial event (with
    no financial events, any snapshot covers), so the UI/export warning
    can distinguish derived covering evidence from no covering snapshot.
    """
    events = stream.events if isinstance(getattr(stream, "events", None), list) else []
    last_financial = -1
    for index, event in enumerate(events):
        if isinstance(event, FINANCIAL_TYPES):
            last_financial = index
    kinds: list[str] = []
    covering_reported = False
    covering_snapshot_present = False
    for index, event in enumerate(events):
        if not isinstance(event, AccountSnapshot):
            continue
        kind = getattr(event, "source_kind", None)
        if kind in _SNAPSHOT_KINDS and kind not in kinds:
            kinds.append(kind)
        if index > last_financial:
            covering_snapshot_present = True
            if kind == "engine_reported":
                covering_reported = True
    return SnapshotEvidence(
        source_kinds=kinds, independent_external_proof=covering_reported,
        covering_snapshot_present=covering_snapshot_present,
    )


def _snapshot_details(
    stream: EventStream, trace: Sequence[TraceStep],
) -> tuple[list[TraceSummaryRow], StateMismatch | None]:
    rows = []
    mismatch = None
    financial_ids: list[str] = []
    previous_positions = None
    expected_positions: dict[str, str] = {}
    prior_positions: dict[str, Decimal] = {
        instrument: Decimal(qty) for instrument, qty in stream.account.opening_positions.items()
    }
    for event, step in zip(stream.events, trace):
        if mismatch is None and isinstance(event, FINANCIAL_TYPES):
            financial_ids.append(event.event_id)
        if step.positions is not previous_positions:
            previous_positions = step.positions
            expected_positions = position_strings(step.positions)
        position_change = {}
        for instrument in sorted(set(step.positions) | set(prior_positions)):
            delta = _add_quantity(
                step.positions.get(instrument, Decimal(0)),
                prior_positions.get(instrument, Decimal(0)).copy_negate(),
            )
            if delta:
                position_change[instrument] = format(delta, "+f")
        prior_positions = step.positions
        detail: dict[str, object] = {"cash_delta_minor": step.cash_delta_minor, "position_change": position_change}
        if isinstance(event, OrderEvent):
            detail["order_id"] = event.order_id
        if isinstance(event, OrderAccepted):
            detail.update(order_side=event.side, order_instrument=event.instrument, order_qty=event.qty)
        elif isinstance(event, Fill):
            detail.update(
                fill_id=event.fill_id, fill_qty=event.qty, fill_price=event.price,
                fill_notional_minor=step.fill.notional_minor if step.fill is not None else None,
            )
        elif isinstance(event, Fee):
            detail.update(fee_id=event.fee_id, fill_id=event.fill_id, fee_amount_minor=event.amount_minor)
        observed = {}
        if isinstance(event, AccountSnapshot):
            observed = {
                "observed_cash_minor": event.cash_minor, "observed_positions": event.positions,
                "observed_fees_total_minor": event.fees_total_minor, "source_kind": event.source_kind,
            }
            if mismatch is None:
                differences = {}
                if event.cash_minor != step.cash_minor:
                    differences.update(
                        expected_cash_minor=step.cash_minor, observed_cash_minor=event.cash_minor,
                        delta_minor=event.cash_minor - step.cash_minor, currency=stream.account.currency,
                    )
                if not positions_match(step.positions, event.positions):
                    differences.update(expected_positions=expected_positions, observed_positions=event.positions)
                if event.fees_total_minor is not None and event.fees_total_minor != step.fees_total_minor:
                    differences.update(expected_fees_total_minor=step.fees_total_minor,
                                       observed_fees_total_minor=event.fees_total_minor)
                if differences:
                    mismatch = StateMismatch(
                        seq=event.seq, event_id=event.event_id, source_kind=event.source_kind,
                        causal_event_ids=financial_ids, **differences,
                    )
                else:
                    financial_ids.clear()
        rows.append(TraceSummaryRow(
            seq=event.seq, event_id=event.event_id, event_type=event.type,
            expected_cash_minor=step.cash_minor, expected_positions=expected_positions,
            expected_fees_total_minor=step.fees_total_minor, **observed, **detail,
        ))
    return rows, mismatch


def _sanitize_digest(value: object) -> str | None:
    """Accept only a well-formed SHA-256 hex digest; anything else is absent.

    A malformed caller-supplied digest must not make report
    construction raise (R2-01): it is treated as no digest, and the
    canonical digest is computed instead.
    """
    if isinstance(value, str) and len(value) == 64 and all(
        char in "0123456789abcdef" for char in value
    ):
        return value
    return None


def _fallback_report(digest: str | None, stream: object) -> AuditReport:
    """Minimal INVALID_INPUT report built only from literal-safe fields."""
    events = getattr(stream, "events", None)
    return AuditReport(
        schema="cashinvariant.report/v1", input_sha256=digest,
        event_count=len(events) if isinstance(events, list) else 0,
        status="INVALID_INPUT",
        reason=ReportReason(
            code="SCHEMA_VALIDATION_ERROR",
            message="Stream could not be structurally validated",
        ),
        invariant_results=unavailable_results(), trace_summary=[],
        snapshot_evidence=SnapshotEvidence(source_kinds=[], independent_external_proof=False),
    )


def validate_stream(stream: EventStream, input_sha256: str | None = None) -> AuditReport:
    """Return a deterministic audit of a normalized event stream.

    Total for any constructible stream, including streams assembled
    with ``model_construct`` and missing fields: the canonical digest
    is computed over a bounded projection, structural
    (``SCHEMA_VALIDATION_ERROR``) and numeric
    (``NUMERIC_RANGE_EXCEEDED``) bounds checks run before identity
    checks and replay, and a final safety net converts any residual
    unexpected failure into a structured INVALID_INPUT report instead
    of raising (R2-01). A malformed ``input_sha256`` argument is
    treated as absent rather than propagated into report
    construction.
    """
    digest = _sanitize_digest(input_sha256)
    if digest is None:
        try:
            digest = _sanitize_digest(getattr(stream, "input_sha256", None))
        except Exception:
            digest = None
    if digest is None:
        digest = _canonical_digest(stream)
    try:
        return _validate_stream(stream, digest)
    except Exception:
        return _fallback_report(digest, stream)


def _validate_stream(stream: EventStream, digest: str | None) -> AuditReport:
    events = getattr(stream, "events", None)
    report_fields = {
        "schema": "cashinvariant.report/v1", "input_sha256": digest,
        "event_count": len(events) if isinstance(events, list) else 0,
    }

    def invalid(reason: ReportReason, violation=None) -> AuditReport:
        return AuditReport(
            **report_fields, status="INVALID_INPUT", reason=reason, first_violation=violation,
            invariant_results=unavailable_results(violation), trace_summary=[],
            snapshot_evidence=_snapshot_evidence(stream),
        )

    structural = structural_reason(stream)
    if structural is not None:
        return invalid(structural)
    numeric_reason = _numeric_range_reason(stream)
    if numeric_reason is not None:
        return invalid(numeric_reason)
    identity = identity_error(stream)
    if identity is not None:
        violation, reason = identity
        return invalid(reason, violation)

    if stream.account.opening_cash_minor < 0 or any(
        Decimal(qty) < 0 for qty in stream.account.opening_positions.values()
    ):
        return invalid(ReportReason(
            code="SCHEMA_VALIDATION_ERROR", message="Negative opening cash or position",
        ))

    ledger = replay(stream)
    trace = ledger.trace
    replay_reason = _replay_range_reason(trace)
    if replay_reason is not None:
        return invalid(replay_reason)
    reason = None
    audited_stream = stream
    safe_trace = trace
    for index, (event, step) in enumerate(zip(stream.events, trace, strict=True)):
        if isinstance(event, Fill) and step.fill.notional_minor is None:
            reason = ReportReason(
                code="SCHEMA_VALIDATION_ERROR",
                message=(
                    f"Fill {id_label(event.event_id)} at seq {seq_label(event.seq)} "
                    "has no accepted order terms"
                ),
            )
            audited_stream = stream.model_copy(update={"events": stream.events[:index + 1]})
            trace = trace[:index + 1]
            safe_trace = trace[:-1]
            break

    evaluation = _evaluate_invariants(audited_stream, trace)
    results = evaluation.results
    first_violation = min(
        (item.first_violation for item in results if item.first_violation is not None),
        key=lambda item: (item.seq, item.invariant_id), default=None,
    )
    rows, mismatch = _snapshot_details(stream, safe_trace)
    totals = None
    if reason is not None:
        status = "INVALID_INPUT"
        results = [
            item if item.status == "FAIL" or item.invariant_id == "INV-01"
            else InvariantResult(item.invariant_id, "NOT_EVALUATED")
            for item in results
        ]
    else:
        state = ledger.state
        totals = AuditTotals(
            cash_minor=state.cash_minor, positions=position_strings(state.positions),
            fees_total_minor=state.fees_total_minor,
        )
        if first_violation is not None:
            status = "FAIL"
        elif evaluation.coverage_reason is not None:
            status, reason = "INCOMPLETE", evaluation.coverage_reason
        else:
            status = "PASS"
    return AuditReport(
        **report_fields, status=status, reason=reason, first_violation=first_violation,
        first_state_mismatch=mismatch, invariant_results=results, trace_summary=rows, totals=totals,
        snapshot_evidence=_snapshot_evidence(stream),
    )
