"""The in-memory audit report and its frozen v1 JSON representation."""

import json

from pydantic import Field

from .invariants import InvariantResult
from .schema import AuditReport as WireAuditReport
from .schema import EventBase, Positions, SnapshotSource, WireModel


class TraceSummaryRow(EventBase):
    event_type: str
    expected_cash_minor: int
    expected_positions: Positions
    expected_fees_total_minor: int
    observed_cash_minor: int | None = None
    observed_positions: Positions | None = None
    observed_fees_total_minor: int | None = None
    source_kind: SnapshotSource | None = None
    cash_delta_minor: int | None = None
    order_id: str | None = None
    order_side: str | None = None
    order_instrument: str | None = None
    order_qty: str | None = None
    fill_id: str | None = None
    fill_qty: str | None = None
    fill_price: str | None = None
    fill_notional_minor: int | None = None
    fee_id: str | None = None
    fee_amount_minor: int | None = None
    position_change: dict[str, str] = Field(default_factory=dict)


class AuditTotals(WireModel):
    cash_minor: int
    positions: Positions
    fees_total_minor: int


class AuditReport(WireAuditReport):
    """Result of validation, including details for in-process consumers."""

    invariant_results: list[InvariantResult]
    trace_summary: list[TraceSummaryRow]
    totals: AuditTotals | None = None


def serialize_report(report: WireAuditReport) -> str:
    """Validate and serialize the report fields defined by cashinvariant.report/v1."""
    payload = report.model_dump(
        include=set(WireAuditReport.model_fields) - {"invariant_results"}, exclude_defaults=True
    )
    results = getattr(report, "invariant_results", None)
    if results is not None:
        payload["invariant_results"] = [
            {
                "invariant_id": result.invariant_id,
                "status": result.status,
                "trigger_count": result.trigger_count,
                "first_seq": result.first_seq,
            }
            for result in results
        ]
    validated = WireAuditReport.model_validate(payload)
    return json.dumps(validated.model_dump(exclude_defaults=True), sort_keys=True, separators=(",", ":"))
