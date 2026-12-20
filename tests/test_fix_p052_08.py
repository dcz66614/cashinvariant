"""FIX-P052-08: packaged fixtures and covering-snapshot warning wording.

Final-review R1 non-blocking findings:
(a) non-editable installs could not collect the E2E tests because the
    UI derived the fixture directory from __file__; the 14 golden
    fixtures now ship as package data.
(b) evidence_warning described an opening-only snapshot as covering
    derived evidence; SnapshotEvidence.covering_snapshot_present now
    lets the warning distinguish the two cases.
"""

from importlib.resources import files
import json
from pathlib import Path

from jsonschema import Draft202012Validator
import pytest

from cashinvariant import validate_stream
from cashinvariant.report import serialize_report
from cashinvariant.schema import AuditReport as WireAuditReport
from cashinvariant.ui.components import evidence_warning
from test_ledger import event_stream
from test_oracle_contract import fill, order, snapshot
from test_schema import GOLDEN_REPORT, published_schema


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_FIXTURES = ROOT / "examples" / "fixtures"


# --- (a) packaged fixtures ---------------------------------------------------


def test_packaged_fixtures_match_examples_byte_for_byte():
    packaged = Path(str(files("cashinvariant") / "fixtures"))
    if not packaged.is_dir():
        pytest.skip(
            "packaged fixtures (cashinvariant/fixtures) are absent in this "
            "install; byte-for-byte comparison applies to a source checkout "
            "or a wheel built with the package data"
        )
    if not EXAMPLES_FIXTURES.is_dir():
        pytest.skip("examples/fixtures absent; not a source checkout")
    packaged_names = sorted(path.name for path in packaged.glob("*.json"))
    examples_names = sorted(path.name for path in EXAMPLES_FIXTURES.glob("*.json"))
    assert packaged_names == examples_names
    assert len(packaged_names) == 14
    for name in examples_names:
        assert (packaged / name).read_bytes() == (EXAMPLES_FIXTURES / name).read_bytes(), name


def test_fixture_dir_resolves_to_the_fourteen_golden_fixtures():
    from cashinvariant.ui.app import FIXTURE_DIR

    assert FIXTURE_DIR.is_dir()
    assert len(sorted(FIXTURE_DIR.glob("*.json"))) == 14


# --- (b) covering_snapshot_present and the three warning states --------------


def _assert_schema_valid(report):
    Draft202012Validator(published_schema("report")).validate(
        json.loads(serialize_report(report))
    )


def test_covering_independent_proof_has_no_warning():
    report = validate_stream(event_stream([
        order("o"), fill("f", "o", "1", "1"), snapshot(900, {"ABC": "1"}),
    ]))
    assert report.status == "PASS"
    assert report.snapshot_evidence.covering_snapshot_present is True
    assert report.snapshot_evidence.independent_external_proof is True
    assert evidence_warning(report) is None
    _assert_schema_valid(report)


def test_covering_derived_snapshot_warns_as_derived_cover():
    report = validate_stream(event_stream([
        order("o"), fill("f", "o", "1", "1"),
        {**snapshot(900, {"ABC": "1"}), "source_kind": "engine_calculated"},
    ]))
    assert report.status == "PASS"
    assert report.snapshot_evidence.covering_snapshot_present is True
    assert report.snapshot_evidence.independent_external_proof is False
    assert evidence_warning(report) == (
        "Snapshot evidence covering the latest financial activity "
        "(engine_calculated) is derived and does not constitute "
        "independent external proof."
    )
    _assert_schema_valid(report)
    payload = json.loads(serialize_report(report))
    assert payload["snapshot_evidence"]["covering_snapshot_present"] is True


def test_opening_snapshot_only_warns_no_covering_snapshot():
    # Only an opening engine_reported snapshot; the fill after it is not
    # covered, so the warning must not call that snapshot covering.
    report = validate_stream(event_stream([
        snapshot(1000, {}), order("o"), fill("f", "o", "1", "1"),
    ]))
    assert report.snapshot_evidence.source_kinds == ["engine_reported"]
    assert report.snapshot_evidence.covering_snapshot_present is False
    assert report.snapshot_evidence.independent_external_proof is False
    assert evidence_warning(report) == (
        "No snapshot covers the latest financial activity. "
        "Snapshot evidence (engine_reported) does not constitute "
        "independent external proof."
    )
    _assert_schema_valid(report)


def test_no_snapshot_still_has_no_warning():
    report = validate_stream(event_stream([order("o"), fill("f", "o", "1", "1")]))
    assert report.snapshot_evidence.source_kinds == []
    assert report.snapshot_evidence.covering_snapshot_present is False
    assert evidence_warning(report) is None
    _assert_schema_valid(report)


def test_snapshot_without_financial_events_covers():
    report = validate_stream(event_stream([
        {**snapshot(1000, {}), "source_kind": "exporter_normalized"},
    ]))
    assert report.snapshot_evidence.covering_snapshot_present is True
    assert report.snapshot_evidence.independent_external_proof is False
    assert evidence_warning(report) == (
        "Snapshot evidence covering the latest financial activity "
        "(exporter_normalized) is derived and does not constitute "
        "independent external proof."
    )
    _assert_schema_valid(report)


def test_pre_fix_report_without_covering_field_still_reads():
    legacy = json.loads(json.dumps(GOLDEN_REPORT))
    del legacy["snapshot_evidence"]["covering_snapshot_present"]
    Draft202012Validator(published_schema("report")).validate(legacy)
    report = WireAuditReport.model_validate(legacy)
    assert report.snapshot_evidence.covering_snapshot_present is False
