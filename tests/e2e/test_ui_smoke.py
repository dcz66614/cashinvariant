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
