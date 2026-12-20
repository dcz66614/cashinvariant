# REVIEW_PACK_04 — P052 CashInvariant 1.0.2 (T018 freeze source, verbatim)

Generated for the T018 re-freeze. Every file below is reproduced
verbatim from the freeze tree; the SHA-256 column is authoritative
and matches `release/RELEASE_MANIFEST.json` in source-release.zip.
Coverage rule and exclusions: see `reviews/PACK_INDEX.md`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `src/cashinvariant/ui/__init__.py` | 32 | `31bcb3bc7f277f13743650e4184ae154b66b56a651f154a5b6630558bb2bfdd8` |
| `src/cashinvariant/ui/app.py` | 9553 | `3fef0e7fa24e70e59c80a431fb670ea02484b9af561fc12422ef7d67f3038b8b` |
| `src/cashinvariant/ui/charts.py` | 2868 | `f5837fdc5cdfdb6feb7a805695b024541bb406b81f07c68e39e82e844437ea5f` |
| `src/cashinvariant/ui/components.py` | 5193 | `7805f2c0e891ca4904b057f050780d5cd5341a50fe3dcbd7079d8289875c5e99` |
| `tests/e2e/test_acceptance.py` | 3147 | `d424c2ded215c7f2311d2e99a4c5242c935be608d9c97bffc1f9e70657a7c3f3` |
| `tests/e2e/test_ui_smoke.py` | 3072 | `d8ae0cea3346de6111d47240af8dcb1a90cb2bdeb08ada2c2a025afb9ebbe26a` |
| `tests/golden/test_fixtures.py` | 4276 | `d4304aa0f3223d647babf417d7c68b4c3173273448888843a5c44c133ebd7816` |
| `tests/mutation/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tests/mutation/test_defect_detection.py` | 2756 | `394026e12665187fb99d95e2e6d9e0830909a0c6c6c446ba9d238cc31726dd2a` |
| `tests/oracle/reference_ledger.py` | 3353 | `3d6fa162275ab8df370e486c5f5888056a015c5af12c39b60d656f4c2ae63912` |
| `tests/property/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `tests/property/test_oracle_parity.py` | 5869 | `fc27915da6f8d81f4ee0aac8be0156becd34e2d252d219b9dd801b81143fb241` |

## `src/cashinvariant/ui/__init__.py`

````
"""Local audit presentation."""
````

## `src/cashinvariant/ui/app.py`

````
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
````

## `src/cashinvariant/ui/charts.py`

````
"""Build audit charts from the validator's event trace."""

from decimal import Decimal
from html import escape

import plotly.graph_objects as go
from plotly.colors import qualitative

from cashinvariant.report import AuditReport


EXPECTED_COLOR = "#2563a2"
OBSERVED_COLOR = "#976a23"
VIOLATION_COLOR = "#b42318"


def cash_figure(report: AuditReport) -> go.Figure:
    trace = report.trace_summary
    snapshots = [row for row in trace if row.observed_cash_minor is not None]
    figure = go.Figure()
    figure.add_scatter(
        name="Expected cash", x=[row.seq for row in trace], y=[row.expected_cash_minor for row in trace],
        mode="lines+markers", line={"color": EXPECTED_COLOR},
    )
    figure.add_scatter(
        name="Observed cash", x=[row.seq for row in snapshots], y=[row.observed_cash_minor for row in snapshots],
        mode="lines+markers", line={"color": OBSERVED_COLOR, "dash": "dash"},
    )
    violation = report.first_violation
    if violation is not None:
        cash = next((row.expected_cash_minor for row in trace if row.seq == violation.seq), None)
        if cash is None:
            cash = violation.expected_cash_minor
        figure.add_scatter(
            name="First violation", x=[violation.seq], y=[cash], mode="markers",
            marker={"color": VIOLATION_COLOR, "size": 12, "symbol": "diamond"},
            text=[escape(violation.code)], hovertemplate="Event seq %{x}<br>%{text}<extra></extra>",
        )
        figure.add_vline(x=violation.seq, line_color=VIOLATION_COLOR, line_dash="dot")
    figure.update_layout(xaxis_title="Event seq", yaxis_title="Cash (minor units)", hovermode="x unified")
    return figure


def positions_figure(report: AuditReport) -> go.Figure:
    trace = report.trace_summary
    snapshots = [row for row in trace if row.observed_positions is not None]
    instruments = {instrument for row in trace for instrument in row.expected_positions}
    instruments.update(instrument for row in snapshots for instrument in row.observed_positions)
    figure = go.Figure()
    for index, instrument in enumerate(sorted(instruments)):
        label = escape(instrument)
        color = qualitative.Plotly[index % len(qualitative.Plotly)]
        figure.add_scatter(
            name=f"{label} expected", x=[row.seq for row in trace],
            y=[Decimal(row.expected_positions.get(instrument, "0")) for row in trace],
            mode="lines+markers", line={"color": color},
        )
        figure.add_scatter(
            name=f"{label} observed", x=[row.seq for row in snapshots],
            y=[Decimal(row.observed_positions.get(instrument, "0")) for row in snapshots],
            mode="lines+markers", line={"color": color, "dash": "dash"},
        )
    figure.update_layout(xaxis_title="Event seq", yaxis_title="Position quantity", hovermode="x unified")
    return figure
````

## `src/cashinvariant/ui/components.py`

````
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
````

## `tests/e2e/test_acceptance.py`

````
"""Integration checks that require AppTest and exercise report export offline."""

from html import unescape
import json
from pathlib import Path
import re
import sys

import pytest
from streamlit.runtime.media_file_manager import MediaFileManager
from streamlit.testing.v1 import AppTest

from cashinvariant.cli import main

from test_ui_smoke import APP, FAIL_FIXTURE, FIXTURE_DIR


def test_upload_and_export(monkeypatch):
    # Keep the real AppTest media manager so the registered report downloads
    # can be fetched after the script run ends.
    managers = []
    original = MediaFileManager.__init__

    def remember_manager(self, *args, **kwargs):
        original(self, *args, **kwargs)
        managers.append(self)

    monkeypatch.setattr(MediaFileManager, "__init__", remember_manager)
    source = (FIXTURE_DIR / f"{FAIL_FIXTURE}.json").read_bytes()
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.file_uploader(key="upload").upload("events.json", source, "application/json").run()
    app.button(key="run").click().run()
    assert not app.exception

    json_button, html_button = [button.proto for button in app.get("download_button")]
    manager = managers[-1]
    report = json.loads(manager.read_file(Path(json_button.url).name).content)
    assert report["status"] == "FAIL"
    assert report["first_violation"]["seq"] == 4
    assert report["first_state_mismatch"]["seq"] == 5

    html_url = manager.execute_deferred(html_button.deferred_file_id)
    html = manager.read_file(Path(html_url).name).content.decode()
    assert "<title>CashInvariant audit report</title>" in html
    assert report["input_sha256"] in html


@pytest.fixture
def block_network():
    # The hook is scoped to this test via the flag. It also sees calls made
    # from Streamlit's AppTest script thread and captures caught exceptions.
    active = True
    attempts = []
    intercepted = {
        "socket.connect", "socket.sendto", "socket.sendmsg", "socket.getaddrinfo",
        "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo",
    }

    def audit(event, args):
        if active and event in intercepted:
            attempts.append(event)
            raise PermissionError(f"T013 offline test blocked {event}")

    sys.addaudithook(audit)
    try:
        yield
    finally:
        active = False
        print(f"Intercepted outbound socket/DNS attempts: {len(attempts)} {attempts}")
        assert not attempts


def test_cli_and_ui_without_network(block_network, tmp_path):
    html = tmp_path / "report.html"
    assert main([
        "audit", str(FIXTURE_DIR / f"{FAIL_FIXTURE}.json"),
        "--report", str(tmp_path / "report.json"), "--html", str(html),
    ]) == 1
    assert not re.search(r"""https?://|wss?://|(?:src|href)=["']//|@import\b""",
                         unescape(html.read_text()), re.IGNORECASE)
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    app.selectbox(key="fixture").select(FAIL_FIXTURE).run()
    app.button(key="run").click().run()
    assert not app.exception
    assert any(">FAIL</h2>" in element.value for element in app.markdown)
````

## `tests/e2e/test_ui_smoke.py`

````
from pathlib import Path

import pytest

from cashinvariant.ui.app import FIXTURE_DIR, audit_input
from cashinvariant.ui.components import invariant_rows, kpis, timeline_rows


try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = Path(__file__).resolve().parents[2] / "src" / "cashinvariant" / "ui" / "app.py"
PASS_FIXTURE = "CI-A-valid-buy"
FAIL_FIXTURE = "CI-G-cash-update-dropped"


@pytest.mark.parametrize(("fixture", "status"), [
    (PASS_FIXTURE, "PASS"),
    (FAIL_FIXTURE, "FAIL"),
    ("CI-L-missing-snapshot", "INCOMPLETE"),
    ("CI-N-unknown-event-type", "INVALID_INPUT"),
])
def test_fixture_audit(fixture, status):
    if AppTest is None:
        report, stream = audit_input(FIXTURE_DIR / f"{fixture}.json")
        assert report.status == status
        assert len(invariant_rows(report)) == 10
        assert kpis(report, stream)["Events"] == report.event_count
        return

    app = AppTest.from_file(str(APP)).run()
    assert not app.exception
    app.selectbox(key="fixture").select(fixture).run()
    app.button(key="run").click().run()
    assert not app.exception
    assert any(f">{status}</h2>" in element.value for element in app.markdown)
    assert len(app.dataframe[0].value) == 10
    assert [button.proto.label for button in app.get("download_button")] == [
        "Download JSON report", "Download HTML report",
    ]
    if status == "FAIL":
        assert '"seq": 4' in app.json[0].value
        assert '"seq": 5' in app.json[1].value
        assert len(app.get("plotly_chart")) == 2
        app.selectbox[1].select_index(3).run()
        assert not app.exception
        assert '"fill_id": "f2"' in app.json[-1].value
        assert '"expected_before"' in app.json[-1].value
        assert '"expected_after"' in app.json[-1].value


@pytest.mark.parametrize(("payload", "status"), [
    ((FIXTURE_DIR / f"{PASS_FIXTURE}.json").read_bytes(), "PASS"),
    (b"{}", "INVALID_INPUT"),
])
def test_upload_audit(payload, status):
    if AppTest is None or not hasattr(AppTest, "file_uploader"):
        report, stream = audit_input(payload)
        assert report.status == status
        assert len(invariant_rows(report)) == 10
        return

    app = AppTest.from_file(str(APP)).run()
    app.file_uploader(key="upload").upload("events.json", payload, "application/json").run()
    app.button(key="run").click().run()
    assert not app.exception
    assert any(f">{status}</h2>" in element.value for element in app.markdown)


def test_report_components_keep_cash_and_witness_sequences():
    report, stream = audit_input(FIXTURE_DIR / f"{FAIL_FIXTURE}.json")
    assert kpis(report, stream)["First violation seq"] == 4
    assert timeline_rows(report, stream.account)[-1] == {
        "Seq": 5, "Type": "ACCOUNT_SNAPSHOT", "Expected cash": "USD -21.50",
        "Observed cash": "USD 225001.00", "Delta (observed − expected)": "USD 225022.50",
        # P2-3 timeline detail columns (review FIX-P052-05).
        "Fill / fee detail": "engine_reported", "Position change": "—",
    }
````

## `tests/golden/test_fixtures.py`

````
from pathlib import Path
import subprocess
import sys

import pytest

from cashinvariant import validate_stream
from cashinvariant.io import InvalidInputError, load_stream
from cashinvariant.ledger import replay


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "examples" / "fixtures"


@pytest.mark.parametrize(("name", "status", "code", "seq"), [
    ("CI-A-valid-buy", "PASS", None, None),
    ("CI-B-partial-fills", "PASS", None, None),
    ("CI-C-buy-then-sell", "PASS", None, None),
    ("CI-D-deposit-withdraw", "PASS", None, None),
    ("CI-E-rejected-order", "PASS", None, None),
    ("CI-F-partial-then-cancel", "PASS", None, None),
    ("CI-G-cash-update-dropped", "FAIL", "CASH_LIMIT_BREACH", 4),
    ("CI-H-fee-overdraft", "FAIL", "CASH_LIMIT_BREACH", 4),
    ("CI-I-overfill", "FAIL", "OVERFILL", 4),
    ("CI-J-oversell", "FAIL", "POSITION_LIMIT_BREACH", 2),
    ("CI-K-duplicate-fee", "FAIL", "INVALID_FEE_ASSOCIATION", 6),
    ("CI-L-missing-snapshot", "INCOMPLETE", "SNAPSHOT_COVERAGE_GAP", None),
    ("CI-M-duplicate-event-id", "INVALID_INPUT", "DUPLICATE_EVENT_ID", None),
    ("CI-N-unknown-event-type", "INVALID_INPUT", "UNKNOWN_EVENT_TYPE", None),
])
def test_golden_status(name, status, code, seq):
    path = FIXTURES / f"{name}.json"
    if status == "INVALID_INPUT":
        with pytest.raises(InvalidInputError) as error:
            load_stream(path)
        assert (error.value.status, error.value.code) == (status, code)
        return

    report = validate_stream(load_stream(path))
    assert report.status == status
    if seq is not None:
        assert (report.first_violation.code, report.first_violation.seq) == (code, seq)
    else:
        assert report.first_violation is None
        assert (report.reason and report.reason.code) == code


@pytest.mark.parametrize(("name", "balances"), [
    ("CI-A-valid-buy", [(-600, {"ABC": "2"})]),
    ("CI-B-partial-fills", [(-200, {"ABC": "1"}), (-700, {"ABC": "3"})]),
    ("CI-C-buy-then-sell", [(-600, {"ABC": "2"}), (200, {"ABC": "0"})]),
    ("CI-D-deposit-withdraw", [(500, {}), (300, {})]),
    ("CI-E-rejected-order", [(0, {})]),
    ("CI-F-partial-then-cancel", [(-200, {"ABC": "1"})]),
])
def test_golden_balances(name, balances):
    stream = load_stream(FIXTURES / f"{name}.json")
    report = validate_stream(stream)
    assert [
        (row.expected_cash_minor - stream.account.opening_cash_minor, row.expected_positions)
        for row in report.trace_summary if row.event_type == "ACCOUNT_SNAPSHOT"
    ] == balances


@pytest.mark.parametrize(("name", "expected"), [
    ("CI-B-partial-fills", [("PARTIALLY_FILLED", 1, 2), ("FILLED", 3, 0)]),
    ("CI-E-rejected-order", [("REJECTED", 0, None)]),
    ("CI-F-partial-then-cancel", [("PARTIALLY_FILLED", 1, 2), ("CANCELLED", 1, 2)]),
])
def test_golden_order_progress(name, expected):
    ledger = replay(load_stream(FIXTURES / f"{name}.json"))
    assert [
        (step.order_after.status, step.order_after.filled_qty, step.order_after.remaining_qty)
        for step in ledger.trace if step.order_after is not None and step.order_after.status != "ACCEPTED"
    ] == expected


def test_cash_update_dropped_witnesses():
    report = validate_stream(load_stream(FIXTURES / "CI-G-cash-update-dropped.json"))
    assert report.first_violation.model_dump(exclude_defaults=True) == {
        "seq": 4,
        "event_id": "e4",
        "invariant_id": "INV-06",
        "code": "CASH_LIMIT_BREACH",
        "expected_cash_minor": -2150,
        "currency": "USD",
        "related_event_ids": ["e1", "e2", "e4"],
    }
    assert report.first_state_mismatch.model_dump(exclude_defaults=True) == {
        "seq": 5,
        "event_id": "e5",
        "expected_cash_minor": -2150,
        "observed_cash_minor": 22500100,
        "delta_minor": 22502250,
        "currency": "USD",
        "source_kind": "engine_reported",
        "causal_event_ids": ["e4"],
    }
    assert report.trace_summary[-1].expected_positions == {"ABC": "2500"}
    assert report.trace_summary[-1].observed_positions == {"ABC": "2500"}


def test_synthetic_exporter():
    output = subprocess.check_output([sys.executable, ROOT / "examples" / "emit_synthetic_rl_env.py"])
    assert validate_stream(load_stream(output)).status == "PASS"
````

## `tests/mutation/__init__.py`

````

````

## `tests/mutation/test_defect_detection.py`

````
import json
from pathlib import Path

import pytest

from cashinvariant import validate_stream
from cashinvariant.io import load_stream
from oracle.reference_ledger import replay as reference_replay


FIXTURES = Path(__file__).resolve().parents[2] / "examples" / "fixtures"


def audit(source):
    return validate_stream(load_stream(json.dumps(source).encode()))


def load_fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_bytes())


def update_last_snapshot(source):
    *preceding, snapshot = source["events"]
    state = reference_replay({**source, "events": preceding})
    snapshot.update(
        cash_minor=state.cash_minor,
        positions={symbol: format(qty, "f") for symbol, qty in state.positions.items()},
        fees_total_minor=state.fees_total_minor,
    )


@pytest.mark.parametrize(("field", "opening_field", "code"), [
    pytest.param("cash_minor", "opening_cash_minor", "CASH_MISMATCH", id="dropped-cash-deduction"),
    pytest.param("positions", "opening_positions", "POSITION_MISMATCH", id="stale-position"),
])
def test_stale_buy_snapshot(field, opening_field, code):
    source = load_fixture("CI-A-valid-buy")
    assert audit(source).status == "PASS"

    source["events"][-1][field] = source["account"][opening_field]
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == code
    assert report.first_state_mismatch.event_id == source["events"][-1]["event_id"]


def test_duplicate_fee():
    source = load_fixture("CI-K-duplicate-fee")
    events = source["events"]
    del events[-2:]
    assert audit(source).status == "PASS"

    fee, snapshot = events[-2:]
    events.extend([{**fee, "seq": 6, "event_id": "e6"}, {**snapshot, "seq": 7, "event_id": "e7"}])
    update_last_snapshot(source)
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "INVALID_FEE_ASSOCIATION"
    assert report.first_violation.event_id == "e6"
    assert report.first_state_mismatch is None


def test_overfill():
    source = load_fixture("CI-A-valid-buy")
    assert audit(source).status == "PASS"

    source["events"][0]["qty"] = "1"
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "OVERFILL"
    assert report.first_state_mismatch is None


def test_oversell():
    source = load_fixture("CI-C-buy-then-sell")
    assert audit(source).status == "PASS"

    sell_order, sell_fill, _ = source["events"][-3:]
    sell_order["qty"] = sell_fill["qty"] = "3"
    update_last_snapshot(source)
    report = audit(source)
    assert report.status == "FAIL"
    assert report.first_violation.code == "POSITION_LIMIT_BREACH"
    assert report.first_state_mismatch is None
````

## `tests/oracle/reference_ledger.py`

````
"""Test-only accounting replay of plain wire dictionaries."""

from dataclasses import dataclass
from decimal import Context, Decimal, MAX_EMAX, MIN_EMIN, localcontext


@dataclass
class ReferenceState:
    cash_minor: int
    positions: dict[str, Decimal]
    fees_total_minor: int
    filled_qty_by_order: dict[str, Decimal]


def replay(stream: dict) -> ReferenceState:
    """Recompute balances in supplied sequence order without using snapshots."""
    account = stream["account"]
    exponent = account["currency_exponent"]
    rounding = account["rounding"]
    active_orders: dict[str, tuple[str, str]] = {}
    state = ReferenceState(
        cash_minor=account["opening_cash_minor"],
        positions={name: Decimal(qty) for name, qty in account["opening_positions"].items()},
        fees_total_minor=0,
        filled_qty_by_order={},
    )

    for event in stream["events"]:
        match event["type"]:
            case "ORDER_ACCEPTED":
                order_id = event["order_id"]
                active_orders[order_id] = (event["instrument"], event["side"])
                state.filled_qty_by_order[order_id] = Decimal(0)
            case "ORDER_REJECTED" | "ORDER_CANCELLED" | "ORDER_EXPIRED":
                active_orders.pop(event["order_id"], None)
            case "FILL":
                order_id = event["order_id"]
                instrument, side = active_orders[order_id]
                qty = Decimal(event["qty"])
                notional = _minor_units(qty, Decimal(event["price"]), exponent, rounding)
                state.filled_qty_by_order[order_id] = _quantity_sum(
                    state.filled_qty_by_order[order_id], qty
                )
                if side == "BUY":
                    state.cash_minor -= notional
                else:
                    state.cash_minor += notional
                    qty = qty.copy_negate()
                state.positions[instrument] = _quantity_sum(
                    state.positions.get(instrument, Decimal(0)), qty
                )
            case "FEE":
                amount = event["amount_minor"]
                state.cash_minor -= amount
                state.fees_total_minor += amount
            case "CASH_ADJUSTMENT":
                state.cash_minor += event["amount_minor"]
            case "ACCOUNT_SNAPSHOT":
                pass
            case unknown:
                raise ValueError(f"Unsupported event type {unknown!r}")
    return state


def _minor_units(qty: Decimal, price: Decimal, exponent: int, rounding: str) -> int:
    # Retain every coefficient digit until the explicit per-fill rounding.
    precision = len(qty.as_tuple().digits) + len(price.as_tuple().digits)
    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)):
        product = qty * price
        sign, digits, scale = product.as_tuple()
        minor = Decimal((sign, digits, scale + exponent))
        return int(minor.to_integral_value(rounding=rounding))


def _quantity_sum(left: Decimal, right: Decimal) -> Decimal:
    # Align both operands to the finer scale and allow one carry digit.
    scale = min(left.as_tuple().exponent, right.as_tuple().exponent)
    precision = max(left.adjusted(), right.adjusted()) - scale + 2
    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)):
        return left + right
````

## `tests/property/__init__.py`

````

````

## `tests/property/test_oracle_parity.py`

````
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
````
