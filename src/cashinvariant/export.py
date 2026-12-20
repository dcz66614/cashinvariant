"""Render an audit as a standalone, offline HTML document."""

from html import escape
import json

from plotly.graph_objects import Figure

from cashinvariant.report import AuditReport
from cashinvariant.schema import EventStream
from cashinvariant.ui.charts import cash_figure, positions_figure
from cashinvariant.ui.components import (
    MISSING, TIMELINE_COLUMNS, evidence_warning, invariant_rows, kpis, status_color, timeline_rows,
)


CSS = """
* { box-sizing: border-box }
body { margin: 0 auto; padding: 2rem; max-width: 76rem; color: #172438;
       background: #fff; font: 16px/1.5 system-ui, sans-serif }
h1, h2, h3 { line-height: 1.2 }
.status { color: white; padding: .5rem 1rem; border-radius: .4rem }
.warning { padding: .75rem; border-radius: .4rem; background: #fdf3e3; border: 1px solid #915500 }
.kpis, .witnesses, .charts { display: grid; gap: 1rem;
                            grid-template-columns: repeat(auto-fit, minmax(min(15rem, 100%), 1fr)) }
.kpis { grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)) }
.kpis div, pre { padding: .75rem; border-radius: .4rem; background: #eef3f8 }
dd { margin: 0; font-weight: 650; font-variant-numeric: tabular-nums }
table { border-collapse: collapse; width: 100%; margin-bottom: 1.5rem }
th, td { text-align: left; padding: .45rem .65rem; border-bottom: 1px solid #cad4df }
thead, tbody tr:nth-child(even) { background: #eef3f8 }
figure { margin: 0; min-width: 0 }
svg { width: 100%; height: auto; font: 12px system-ui, sans-serif }
ul { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: .25rem 1rem }
pre { white-space: pre-wrap; overflow-wrap: anywhere }
code { overflow-wrap: anywhere }
"""


def _table(columns, rows) -> str:
    headings = "".join(f'<th scope="col">{escape(name)}</th>' for name in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(row[column]))}</td>" for column in columns) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table>"


def _static_chart(title: str, figure: Figure) -> str:
    """Render the traces as SVG without bundling the Plotly JavaScript runtime."""
    series = [
        (trace, [(x, y) for x, y in zip(trace.x, trace.y, strict=True) if y is not None])
        for trace in figure.data
    ]
    points = [point for _, values in series for point in values]
    if not points:
        return f"<figure><h3>{title}</h3><p>No trace data available.</p></figure>"
    xs, ys = zip(*points, strict=True)
    markers = [shape.x0 for shape in figure.layout.shapes]
    x_start, x_end = min((*xs, *markers)), max((*xs, *markers))
    y_start, y_end = min(ys), max(ys)

    def plot_x(seq):
        return 75 + 440 * ((seq - x_start) / (x_end - x_start) if x_start != x_end else .5)

    def plot_y(value):
        return 190 - 155 * float((value - y_start) / (y_end - y_start) if y_start != y_end else .5)

    marks = [
        f'<path d="M{plot_x(seq):.2f} 35V190" stroke="#b42318" stroke-dasharray="3 4"/>'
        for seq in markers
    ]
    legend = []
    for trace, values in series:
        color = trace.line.color or trace.marker.color
        legend.append(f'<li><span style="color:{color}">●</span> {trace.name}</li>')
        if not values:
            continue
        if len(values) == 1:
            seq, value = values[0]
            marks.append(f'<circle cx="{plot_x(seq):.2f}" cy="{plot_y(value):.2f}" r="4" fill="{color}"/>')
            continue
        coords = " ".join(f"{plot_x(x):.2f},{plot_y(y):.2f}" for x, y in values)
        dash = ' stroke-dasharray="7 4"' if trace.line.dash == "dash" else ""
        marks.append(f'<polyline points="{coords}" stroke="{color}" stroke-width="2" fill="none"{dash}/>')

    x_ticks = (x_start,) if x_start == x_end else (x_start, x_end)
    y_ticks = (y_start,) if y_start == y_end else (y_start, y_end)
    labels = [
        f'<text x="{plot_x(x):.2f}" y="207" text-anchor="middle">{x}</text>' for x in x_ticks
    ] + [
        f'<text x="70" y="{plot_y(y) + 4:.2f}" text-anchor="end">{y}</text>' for y in y_ticks
    ]
    return f"""<figure><h3>{title}</h3>
<svg viewBox="0 0 540 245" role="img" aria-label="{title}">
<text x="75" y="22">{figure.layout.yaxis.title.text}</text>
<path d="M75 35V190H515" stroke="#8292a6" fill="none"/>
{"".join(marks)}{"".join(labels)}
<text x="295" y="235" text-anchor="middle">Event seq</text>
</svg><ul>{"".join(legend)}</ul></figure>"""


def _witness(title, witness) -> str:
    content = "<p>None recorded.</p>"
    if witness is not None:
        data = json.dumps(witness.model_dump(exclude_none=True), indent=2, ensure_ascii=False)
        content = f"<pre>{escape(data)}</pre>"
    return f"<section><h3>{title}</h3>{content}</section>"


def render_html(report: AuditReport, stream_meta: EventStream | None) -> str:
    """Render the audit with optional source metadata and raw witness events."""
    account = stream_meta.account if stream_meta is not None else None
    metrics = "".join(
        f"<div><dt>{escape(label)}</dt><dd>{escape(str(value))}</dd></div>"
        for label, value in kpis(report, stream_meta).items()
    )
    invariants = invariant_rows(report)
    reason = ""
    if report.reason is not None:
        reason = f"<p>{escape(report.reason.code)} · {escape(report.reason.message)}</p>"
    warning_text = evidence_warning(report)
    warning = f'<p class="warning">{escape(warning_text)}</p>' if warning_text is not None else ""
    related_ids = set()
    if report.first_violation is not None:
        related_ids.update(report.first_violation.related_event_ids)
        related_ids.add(report.first_violation.event_id)
    if report.first_state_mismatch is not None:
        related_ids.update(report.first_state_mismatch.causal_event_ids)
        related_ids.add(report.first_state_mismatch.event_id)
    related = ""
    if related_ids and stream_meta is not None:
        events = [event.model_dump() for event in stream_meta.events if event.event_id in related_ids]
        related = (
            "<details><summary>Causal and related events</summary>"
            f"<pre>{escape(json.dumps(events, indent=2, ensure_ascii=False))}</pre></details>"
        )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>CashInvariant audit report</title>
<style>{CSS}</style>
</head>
<body>
<h1>CashInvariant audit report</h1>
<h2 class="status" style="background:{status_color(report.status)}">{report.status}</h2>
{reason}
{warning}
<p>Input SHA-256 <code>{escape(report.input_sha256 or MISSING)}</code></p>
<dl class="kpis">{metrics}</dl>
<h2>First-violation details</h2>
<div class="witnesses">
{_witness("First violation", report.first_violation)}
{_witness("First state mismatch", report.first_state_mismatch)}
</div>
{related}
<h2>Cash and positions</h2>
<div class="charts">
{_static_chart("Cash", cash_figure(report))}
{_static_chart("Positions", positions_figure(report))}
</div>
<h2>Invariant matrix</h2>
{_table(invariants[0], invariants)}
<h2>Event timeline</h2>
{_table(TIMELINE_COLUMNS, timeline_rows(report, account))}
</body>
</html>
"""
