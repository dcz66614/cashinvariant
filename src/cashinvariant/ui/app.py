"""Streamlit entry point for local CashInvariant audits."""

from importlib.resources import files
import json
from pathlib import Path

import streamlit as st

from cashinvariant.diagnostics import validate_stream
from cashinvariant.export import render_html
from cashinvariant.invariants import unavailable_results
from cashinvariant.io import InvalidInputError, load_stream
from cashinvariant.report import AuditReport, serialize_report
from cashinvariant.schema import EventStream, ReportReason, SnapshotEvidence
from cashinvariant.ui.charts import cash_figure, positions_figure
from cashinvariant.ui.components import evidence_warning, invariant_rows, kpis, status_color, timeline_rows


def _fixture_dir() -> Path:
    """Locate the golden fixtures in editable and non-editable installs.

    The fixtures ship as package data (cashinvariant/fixtures), so a
    wheel install finds them via importlib.resources even though
    __file__ then lives in site-packages (FIX-P052-08). A source
    checkout without the packaged copy falls back to examples/fixtures.
    """
    packaged = Path(str(files("cashinvariant") / "fixtures"))
    if packaged.is_dir():
        return packaged
    return Path(__file__).resolve().parents[3] / "examples" / "fixtures"


FIXTURE_DIR = _fixture_dir()
REBATE_DEMO_LABEL = "DEMO-rebate (synthetic)"


def rebate_demo_bytes() -> bytes:
    """A synthetic demo stream with a negative fee (rebate), built in code.

    This is a UI demo only; it is not one of the 14 golden fixtures.
    """
    document = {
        "schema": "cashinvariant.events/v1",
        "account": {
            "account_id": "SYNTH-DEMO-REBATE", "mode": "CASH_LONG_ONLY", "currency": "USD",
            "currency_exponent": 2, "rounding": "ROUND_HALF_EVEN",
            "opening_cash_minor": 10000, "opening_positions": {},
        },
        "coverage": {"complete": True, "snapshot_policy": "after_each_financial_event"},
        "events": [
            {"seq": 1, "event_id": "e1", "type": "ORDER_ACCEPTED", "order_id": "o1",
             "side": "BUY", "instrument": "ABC", "qty": "2"},
            {"seq": 2, "event_id": "e2", "type": "FILL", "fill_id": "f1", "order_id": "o1",
             "qty": "2", "price": "3.00"},
            {"seq": 3, "event_id": "e3", "type": "ACCOUNT_SNAPSHOT", "cash_minor": 9400,
             "positions": {"ABC": "2"}, "source_kind": "engine_reported"},
            {"seq": 4, "event_id": "e4", "type": "FEE", "fee_id": "fee1", "fill_id": "f1",
             "amount_minor": -50, "currency": "USD"},
            {"seq": 5, "event_id": "e5", "type": "ACCOUNT_SNAPSHOT", "cash_minor": 9450,
             "positions": {"ABC": "2"}, "source_kind": "engine_reported", "fees_total_minor": -50},
        ],
    }
    return json.dumps(document).encode("utf-8")


def audit_input(source: bytes | Path) -> tuple[AuditReport, EventStream | None]:
    try:
        stream = load_stream(source)
    except InvalidInputError as exc:
        return AuditReport(
            schema="cashinvariant.report/v1", status="INVALID_INPUT", event_count=0,
            input_sha256=exc.input_sha256, reason=ReportReason(code=exc.code, message=str(exc)),
            invariant_results=unavailable_results(), trace_summary=[],
            snapshot_evidence=SnapshotEvidence(source_kinds=[], independent_external_proof=False),
        ), None
    return validate_stream(stream), stream


def show_witnesses(report: AuditReport, stream: EventStream | None) -> None:
    st.subheader("First-violation details")
    violation, mismatch = report.first_violation, report.first_state_mismatch
    related_ids = set(violation.related_event_ids if violation is not None else ())
    related_ids.update(mismatch.causal_event_ids if mismatch is not None else ())
    violation_column, mismatch_column = st.columns(2)
    for column, title, witness in (
        (violation_column, "First violation", violation),
        (mismatch_column, "First state mismatch", mismatch),
    ):
        column.markdown(f"**{title}**")
        if witness is None:
            column.caption("None recorded")
        else:
            related_ids.add(witness.event_id)
            column.json(witness.model_dump(exclude_none=True))
    if related_ids and stream is not None:
        with st.expander("Causal and related events"):
            st.json([event.model_dump() for event in stream.events if event.event_id in related_ids])


def show_event_details(report: AuditReport, stream: EventStream, focused_seq: int | None) -> None:
    trace = report.trace_summary
    indices = {row.seq: index for index, row in enumerate(trace)}
    with st.expander("Inspect an event", expanded=focused_seq is not None):
        index = st.selectbox(
            "Event sequence", range(len(trace)), index=indices.get(focused_seq, 0),
            format_func=lambda i: f"{trace[i].seq} · {trace[i].event_type}",
            key=f"event-{report.input_sha256}-{focused_seq}",
        )
        event = stream.events[index]
        row = trace[index]
        if index:
            previous = trace[index - 1]
            before = {"cash_minor": previous.expected_cash_minor, "positions": previous.expected_positions}
        else:
            before = {"cash_minor": stream.account.opening_cash_minor, "positions": stream.account.opening_positions}
        after = {"cash_minor": row.expected_cash_minor, "positions": row.expected_positions}
        st.json({"event": event.model_dump(), "expected_before": before, "expected_after": after})


def show_report(report: AuditReport, stream: EventStream | None) -> None:
    st.markdown(
        f'<h2 style="color:white;background:{status_color(report.status)};'
        f'padding:.5rem 1rem;border-radius:.4rem">{report.status}</h2>',
        unsafe_allow_html=True,
    )
    if report.reason is not None:
        st.text(f"{report.reason.code} · {report.reason.message}")
    warning = evidence_warning(report)
    if warning is not None:
        st.warning(warning)
    if stream is not None:
        completeness = "complete" if stream.coverage.complete else "incomplete"
        st.caption(f"{stream.schema_version} · {completeness} · {stream.coverage.snapshot_policy}")
    for column, (label, value) in zip(st.columns(6), kpis(report, stream).items(), strict=True):
        column.metric(label, value, width="content")

    show_witnesses(report, stream)
    focused_seq = None
    if report.trace_summary:
        st.subheader("Cash and positions")
        cash_column, position_column = st.columns(2)
        cash = cash_figure(report)
        cash.update_layout(clickmode="event+select")
        if stream is not None:
            cash.update_yaxes(title_text=f"Cash ({stream.account.currency} minor units)")
        clicked = cash_column.plotly_chart(
            cash, key=f"cash-{report.input_sha256}", on_select="rerun", selection_mode="points",
            config={"displaylogo": False},
        )
        if clicked.selection.points:
            focused_seq = clicked.selection.points[-1]["x"]
        positions = positions_figure(report)
        if positions.data:
            position_column.plotly_chart(positions, config={"displaylogo": False})
        else:
            position_column.caption("No positions in the trace")

    st.subheader("Invariant matrix")
    st.dataframe(invariant_rows(report), hide_index=True, width="stretch")
    st.subheader("Event timeline")
    if report.trace_summary:
        st.dataframe(timeline_rows(report, stream.account if stream else None), hide_index=True, width="stretch")
        if stream is not None:
            show_event_details(report, stream, focused_seq)
    else:
        st.caption("No event trace available")
    st.download_button(
        "Download JSON report", serialize_report(report) + "\n", "report.json",
        mime="application/json", on_click="ignore",
    )
    st.download_button(
        "Download HTML report", lambda: render_html(report, stream), "report.html",
        mime="text/html", on_click="ignore",
    )


def main() -> None:
    st.set_page_config(page_title="CashInvariant", layout="wide")
    st.title("CashInvariant")
    st.caption("Audit cash and positions for cash-only, long-only simulation accounts. Input stays in this local session.")
    upload_column, fixture_column = st.columns(2)
    upload = upload_column.file_uploader("Import JSON event stream", type=["json"], key="upload")
    fixtures = {path.stem: path for path in sorted(FIXTURE_DIR.glob("*.json"))}
    options = [*fixtures, REBATE_DEMO_LABEL]
    fixture = fixture_column.selectbox("Synthetic fixture", options, key="fixture", disabled=upload is not None)
    if upload is not None:
        source = upload.getvalue()
        source_key = upload.file_id
        upload_column.caption(f"{upload.name} · {upload.size:,} bytes")
    elif fixture == REBATE_DEMO_LABEL:
        source = rebate_demo_bytes()
        source_key = REBATE_DEMO_LABEL
        fixture_column.caption("Synthetic demo built in code: a buy with a negative-fee rebate.")
    else:
        source = fixtures.get(fixture)
        source_key = source
    if st.button("Run audit", type="primary", disabled=source is None, key="run"):
        st.session_state["audit"] = (source_key, *audit_input(source))
    if "audit" in st.session_state:
        audited_source, report, stream = st.session_state["audit"]
        if audited_source == source_key:
            show_report(report, stream)
        else:
            del st.session_state["audit"]


if __name__ == "__main__":
    main()
