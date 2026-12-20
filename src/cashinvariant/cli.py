"""Command-line interface for local CashInvariant audits."""

import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from .diagnostics import validate_stream
from .invariants import unavailable_results
from .io import InvalidInputError, load_stream
from .report import AuditReport, serialize_report
from .schema import ReportReason, SnapshotEvidence


EXIT_CODES = {"PASS": 0, "FAIL": 1, "INVALID_INPUT": 2, "INCOMPLETE": 3}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cashinvariant",
        description="CashInvariant: independent cash-position conservation validator for trading simulation accounts.",
    )
    subparsers = parser.add_subparsers(dest="command")
    audit = subparsers.add_parser("audit", help="Audit a cashinvariant.events/v1 JSON event stream.")
    audit.add_argument("input", type=Path, help="Path to the events JSON file.")
    audit.add_argument("--report", type=Path, required=True, metavar="PATH", help="Path for the JSON audit report.")
    audit.add_argument("--html", type=Path, metavar="PATH", help="Path for a standalone HTML audit report.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    if args.html is not None and args.report.resolve() == args.html.resolve():
        parser.error("--report and --html need separate paths")

    try:
        stream = load_stream(args.input)
    except InvalidInputError as exc:
        print(f"cashinvariant audit: {str(args.input)!r}: {exc}", file=sys.stderr)
        stream = None
        report = AuditReport(
            schema="cashinvariant.report/v1",
            status="INVALID_INPUT",
            event_count=0,
            input_sha256=exc.input_sha256,
            reason=ReportReason(code=exc.code, message=str(exc)),
            invariant_results=unavailable_results(),
            trace_summary=[],
            snapshot_evidence=SnapshotEvidence(source_kinds=[], independent_external_proof=False),
        )
    else:
        report = validate_stream(stream)

    outputs = [(args.report, serialize_report(report) + "\n")]
    if args.html is not None:
        from .export import render_html

        outputs.append((args.html, render_html(report, stream)))
    for destination, payload in outputs:
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=destination.parent) as directory:
                staged_report = Path(directory) / "report"
                staged_report.write_bytes(payload.encode("utf-8"))
                staged_report.replace(destination)
        except OSError as exc:
            print(f"cashinvariant audit: could not write report {str(destination)!r}: {exc.strerror}", file=sys.stderr)
            return EXIT_CODES["INVALID_INPUT"]

    print(f"{report.status} ({report.event_count} events)")
    return EXIT_CODES[report.status]
