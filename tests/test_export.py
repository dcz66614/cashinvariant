from decimal import Decimal
import hashlib
from pathlib import Path

import pytest
from plotly.graph_objects import Figure

from cashinvariant.cli import main
from cashinvariant.diagnostics import validate_stream
from cashinvariant.export import render_html
from cashinvariant.io import load_stream
from cashinvariant.ui.charts import cash_figure, positions_figure


CI_G = Path(__file__).resolve().parents[1] / "examples" / "fixtures" / "CI-G-cash-update-dropped.json"


def test_chart_traces_show_event_sequences_and_only_observed_snapshots():
    report = validate_stream(load_stream(CI_G))
    cash = cash_figure(report)
    positions = positions_figure(report)
    assert isinstance(cash, Figure)
    assert [trace.name for trace in cash.data] == ["Expected cash", "Observed cash", "First violation"]
    assert cash.data[0].x == (1, 2, 3, 4, 5)
    assert cash.data[0].y == (25000100, 22500100, 22500100, -2150, -2150)
    assert cash.data[1].x == (3, 5)
    assert cash.data[1].y == (22500100, 22500100)
    assert cash.data[2].x == (4,)
    assert cash.data[2].y == (-2150,)
    assert cash.layout.shapes[0].x0 == 4
    assert isinstance(positions, Figure)
    assert [trace.name for trace in positions.data] == ["ABC expected", "ABC observed"]
    assert positions.data[0].x == (1, 2, 3, 4, 5)
    assert positions.data[0].y == (0, 250, 250, 2500, 2500)
    assert positions.data[1].x == (3, 5)
    assert positions.data[1].y == (250, 2500)


def test_position_chart_distinguishes_an_omitted_position_from_an_omitted_snapshot():
    stream = load_stream(CI_G)
    first_snapshot = stream.events[2]
    first_snapshot.positions = {"OTHER": "1.125"}
    report = validate_stream(stream)
    traces = {trace.name: trace for trace in positions_figure(report).data}
    assert traces["ABC observed"].x == (3, 5)
    assert traces["ABC observed"].y == (0, 2500)
    assert traces["OTHER observed"].y == (Decimal("1.125"), 0)


def test_html_is_offline_and_contains_ci_g_evidence():
    stream = load_stream(CI_G)
    html = render_html(validate_stream(stream), stream)
    assert "http://" not in html
    assert "https://" not in html
    assert "<script" not in html
    assert "default-src 'none'" in html
    assert html.count("<svg") == 2
    assert ">FAIL</h2>" in html
    assert "First violation seq</dt><dd>4</dd>" in html
    assert "<td>USD -21.50</td><td>USD 225001.00</td><td>USD 225022.50</td>" in html
    assert "CASH_LIMIT_BREACH" in html
    assert "First state mismatch" in html
    assert "causal_event_ids" in html
    assert "INV-10" in html
    assert hashlib.sha256(CI_G.read_bytes()).hexdigest() in html


def test_html_escapes_raw_witnesses_and_instrument_labels():
    stream = load_stream(CI_G)
    stream.events[0].instrument = "<img src=x onerror=alert(1)>"
    html = render_html(validate_stream(stream), stream)
    assert "<img" not in html
    assert "&lt;img" in html


@pytest.mark.parametrize(("valid_input", "status", "code"), [
    (True, "FAIL", 1),
    (False, "INVALID_INPUT", 2),
])
def test_cli_writes_json_and_html(valid_input, status, code, tmp_path):
    bad_input = tmp_path / "invalid.json"
    bad_input.write_text("{}")
    path = CI_G if valid_input else bad_input
    report = tmp_path / "out" / "report.json"
    html = tmp_path / "out" / "report.html"
    assert main(["audit", str(path), "--report", str(report), "--html", str(html)]) == code
    assert f'"status":"{status}"' in report.read_text()
    html_text = html.read_text()
    assert f">{status}</h2>" in html_text
    assert hashlib.sha256(path.read_bytes()).hexdigest() in html_text


def test_cli_rejects_colliding_report_paths(tmp_path):
    report = tmp_path / "report"
    with pytest.raises(SystemExit) as error:
        main(["audit", str(CI_G), "--report", str(report), "--html", str(report)])
    assert error.value.code == 2
    assert not report.exists()
