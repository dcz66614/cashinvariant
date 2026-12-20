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
