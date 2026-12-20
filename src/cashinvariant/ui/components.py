"""Framework-independent formatting and table data for audit reports."""

from cashinvariant.invariants import CODES, unavailable_results
from cashinvariant.report import AuditReport, TraceSummaryRow
from cashinvariant.schema import AccountHeader, EventStream, OrderEvent, ReportStatus


STATUS_COLORS = {
    "PASS": "#13734b",
    "FAIL": "#b42318",
    "INCOMPLETE": "#915500",
    "INVALID_INPUT": "#b42318",
}
MISSING = "—"
TIMELINE_COLUMNS = (
    "Seq", "Type", "Expected cash", "Observed cash", "Delta (observed − expected)",
    "Fill / fee detail", "Position change",
)


def status_color(status: ReportStatus) -> str:
    return STATUS_COLORS[status]


def format_cash(amount: int | None, account: AccountHeader | None) -> str:
    if amount is None:
        return MISSING
    if account is None:
        return f"{amount} minor units"
    exponent = account.currency_exponent
    digits = str(abs(amount))
    if exponent:
        digits = digits.zfill(exponent + 1)
        digits = f"{digits[:-exponent]}.{digits[-exponent:]}"
    sign = "-" if amount < 0 else ""
    return f"{account.currency} {sign}{digits}"


def cash_delta(expected: int, observed: int | None) -> int | None:
    return None if observed is None else observed - expected


def evidence_warning(report: AuditReport) -> str | None:
    """Visible qualification when snapshot evidence is not independent proof.

    Independent proof requires an engine_reported snapshot at or after
    the last financial event (ADR-003 addendum); an earlier
    engine_reported snapshot does not cover later activity. The wording
    distinguishes a derived covering snapshot from no covering snapshot
    at all (FIX-P052-08), using covering_snapshot_present on the report.
    """
    evidence = report.snapshot_evidence
    if evidence is None or not evidence.source_kinds or evidence.independent_external_proof:
        return None
    kinds = ", ".join(evidence.source_kinds)
    if evidence.covering_snapshot_present:
        return (
            f"Snapshot evidence covering the latest financial activity ({kinds}) "
            "is derived and does not constitute independent external proof."
        )
    return (
        "No snapshot covers the latest financial activity. "
        f"Snapshot evidence ({kinds}) does not constitute independent external proof."
    )


def kpis(report: AuditReport, stream: EventStream | None) -> dict[str, int | str]:
    trace, totals = report.trace_summary, report.totals
    deltas = (
        abs(row.observed_cash_minor - row.expected_cash_minor)
        for row in trace if row.observed_cash_minor is not None
    )
    account = stream.account if stream is not None else None
    return {
        "Events": report.event_count,
        "Orders": len({event.order_id for event in stream.events if isinstance(event, OrderEvent)})
        if stream is not None else MISSING,
        "Fills": sum(event.type == "FILL" for event in stream.events) if stream is not None else MISSING,
        "Total fees": format_cash(totals.fees_total_minor if totals is not None else None, account),
        "First violation seq": report.first_violation.seq if report.first_violation is not None else MISSING,
        "Max cash delta": format_cash(max(deltas, default=None), account),
    }


def invariant_rows(report: AuditReport) -> list[dict[str, str]]:
    return [
        {
            "Invariant": result.invariant_id,
            "Check": CODES[result.invariant_id].replace("_", " ").title(),
            "Status": result.status,
            "Triggers": str(result.trigger_count),
            "First violation seq": str(result.first_violation.seq) if result.first_violation is not None else MISSING,
        }
        for result in report.invariant_results or unavailable_results()
    ]


def _event_detail(row: TraceSummaryRow, account: AccountHeader | None) -> str:
    if row.event_type == "FILL":
        return (
            f"{row.fill_id} · {row.fill_qty} @ {row.fill_price} · "
            f"notional {format_cash(row.fill_notional_minor, account)}"
        )
    if row.event_type == "FEE":
        return f"{row.fee_id} → {row.fill_id} · {format_cash(row.fee_amount_minor, account)}"
    if row.event_type == "ORDER_ACCEPTED":
        return f"{row.order_id} {row.order_side} {row.order_qty} {row.order_instrument}"
    if row.event_type == "CASH_ADJUSTMENT":
        return f"cash {format_cash(row.cash_delta_minor, account)}"
    if row.event_type == "ACCOUNT_SNAPSHOT":
        return row.source_kind or MISSING
    return row.order_id or MISSING


def timeline_rows(report: AuditReport, account: AccountHeader | None) -> list[dict[str, int | str]]:
    return [
        dict(zip(TIMELINE_COLUMNS, (
            row.seq, row.event_type, format_cash(row.expected_cash_minor, account),
            format_cash(row.observed_cash_minor, account),
            format_cash(cash_delta(row.expected_cash_minor, row.observed_cash_minor), account),
            _event_detail(row, account),
            ", ".join(f"{instrument} {delta}" for instrument, delta in row.position_change.items()) or MISSING,
        ), strict=True))
        for row in report.trace_summary
    ]
