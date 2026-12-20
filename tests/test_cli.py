from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from jsonschema import Draft202012Validator
import pytest


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples" / "fixtures"
REPORT_SCHEMA = Draft202012Validator(json.loads((ROOT / "schemas" / "report-v1.schema.json").read_bytes()))


def audit(source, destination):
    return subprocess.run(
        [sys.executable, "-m", "cashinvariant", "audit", str(source), "--report", str(destination)],
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(("fixture", "status", "exit_code", "reason"), [
    ("CI-A-valid-buy", "PASS", 0, None),
    ("CI-G-cash-update-dropped", "FAIL", 1, None),
    ("CI-M-duplicate-event-id", "INVALID_INPUT", 2, "DUPLICATE_EVENT_ID"),
    ("CI-L-missing-snapshot", "INCOMPLETE", 3, "SNAPSHOT_COVERAGE_GAP"),
])
def test_cli_exit_and_report(fixture, status, exit_code, reason, tmp_path):
    source = FIXTURES / f"{fixture}.json"
    destination = tmp_path / "out" / "report.json"

    result = audit(source, destination)
    assert result.returncode == exit_code, result.stderr
    raw_report = destination.read_bytes()
    report = json.loads(raw_report)
    REPORT_SCHEMA.validate(report)
    assert report["status"] == status
    assert report["input_sha256"] == sha256(source.read_bytes()).hexdigest()
    assert result.stdout.splitlines() == [f"{status} ({report['event_count']} events)"]
    assert (report.get("reason") or {}).get("code") == reason
    if status == "INVALID_INPUT":
        assert "Duplicate event ID" in result.stderr
    else:
        assert result.stderr == ""
        assert report["event_count"] == len(json.loads(source.read_bytes())["events"])
    if status == "FAIL":
        assert report["first_violation"]["event_id"] == "e4"
        assert report["first_state_mismatch"]["delta_minor"] == 22502250

    repeated = audit(source, destination)
    assert repeated.returncode == exit_code
    assert destination.read_bytes() == raw_report


def test_cli_missing_file(tmp_path):
    destination = tmp_path / "report.json"
    result = audit(tmp_path / "missing.json", destination)
    assert result.returncode == 2
    assert "missing.json" in result.stderr
    assert "Could not read input path" in result.stderr
    report = json.loads(destination.read_bytes())
    REPORT_SCHEMA.validate(report)
    assert result.stdout.splitlines() == ["INVALID_INPUT (0 events)"]
    assert report["status"] == "INVALID_INPUT"
    assert report["input_sha256"] is None
    assert report["reason"]["code"] == "INPUT_READ_ERROR"


def test_cli_cannot_write_report_to_directory(tmp_path):
    result = audit(FIXTURES / "CI-A-valid-buy.json", tmp_path)
    assert result.returncode == 2
    assert result.stdout == ""
    assert "could not write report" in result.stderr
    assert tmp_path.is_dir()
