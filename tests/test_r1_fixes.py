"""Regression tests for final-review R1 findings R1-02 and R1-03 (FIX-P052-07).

R1-02: the programmatic API accepted field values the JSON contract
rejects (negative or exponent-form fill prices, zero quantities, a
MARGIN account mode). R1-03: sign-contradictory cash adjustments
(DEPOSIT -100, WITHDRAWAL +100) were applied as reverse adjustments
instead of being rejected (PROJECT_BOOK §7.4).

Every illegal variant below is asserted on both entries: the JSON
loader must refuse it, and the same value injected past model
validation via ``model_copy`` must make ``validate_stream`` return
INVALID_INPUT / SCHEMA_VALIDATION_ERROR (ADR-004).
"""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from cashinvariant import validate_stream
from cashinvariant.cli import main
from cashinvariant.io import InvalidInputError, load_stream
from test_ledger import event_stream
from test_oracle_contract import adjustment, fill, order, snapshot

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "examples" / "fixtures"
CI_A = "CI-A-valid-buy.json"
CI_D = "CI-D-deposit-withdraw.json"


def fixture_document(name: str) -> dict:
    return json.loads((FIXTURES / name).read_bytes())


def set_path(document: dict, path: tuple, value) -> None:
    target = document
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value


def copy_event(index: int, **update):
    def inject(stream):
        stream.events[index] = stream.events[index].model_copy(update=update)
        return stream
    return inject


def copy_account(**update):
    def inject(stream):
        stream.account = stream.account.model_copy(update=update)
        return stream
    return inject


def copy_stream(**update):
    return lambda stream: stream.model_copy(update=update)


# (fixture, JSON path, JSON value, programmatic injection)
ILLEGAL_VARIANTS = [
    # R1-02 reproductions on CI-A (events: 0 order, 1 fill, 2 snapshot).
    pytest.param(CI_A, ("events", 1, "price"), "-1", copy_event(1, price="-1"), id="fill-price-negative"),
    pytest.param(CI_A, ("events", 1, "price"), "1E2", copy_event(1, price="1E2"), id="fill-price-exponent"),
    pytest.param(CI_A, ("events", 1, "price"), "-0.5", copy_event(1, price="-0.5"), id="fill-price-negative-fraction"),
    pytest.param(CI_A, ("events", 1, "qty"), "0", copy_event(1, qty="0"), id="fill-qty-zero"),
    pytest.param(CI_A, ("events", 1, "qty"), "-3", copy_event(1, qty="-3"), id="fill-qty-negative"),
    pytest.param(CI_A, ("events", 1, "qty"), "1E1", copy_event(1, qty="1E1"), id="fill-qty-exponent"),
    pytest.param(CI_A, ("events", 0, "qty"), "0", copy_event(0, qty="0"), id="order-qty-zero"),
    pytest.param(CI_A, ("account", "mode"), "MARGIN", copy_account(mode="MARGIN"), id="account-mode-margin"),
    pytest.param(CI_A, ("account", "currency_exponent"), 19, copy_account(currency_exponent=19), id="exponent-19"),
    pytest.param(CI_A, ("account", "currency_exponent"), -1, copy_account(currency_exponent=-1), id="exponent-negative"),
    pytest.param(
        CI_A, ("schema",), "cashinvariant.events/v2",
        copy_stream(schema_version="cashinvariant.events/v2"), id="schema-v2",
    ),
    # R1-03 reproductions on CI-D (events: 0 DEPOSIT +500, 2 WITHDRAWAL -200).
    pytest.param(CI_D, ("events", 0, "amount_minor"), -100, copy_event(0, amount_minor=-100), id="deposit-negative"),
    pytest.param(CI_D, ("events", 0, "amount_minor"), 0, copy_event(0, amount_minor=0), id="deposit-zero"),
    pytest.param(CI_D, ("events", 2, "amount_minor"), 100, copy_event(2, amount_minor=100), id="withdrawal-positive"),
    pytest.param(CI_D, ("events", 2, "amount_minor"), 0, copy_event(2, amount_minor=0), id="withdrawal-zero"),
    pytest.param(CI_D, ("events", 0, "kind"), "WIRE", copy_event(0, kind="WIRE"), id="adjustment-kind-unknown"),
]


@pytest.mark.parametrize(("fixture", "path", "value", "inject"), ILLEGAL_VARIANTS)
def test_illegal_variant_rejected_by_json_loader(fixture, path, value, inject):
    document = fixture_document(fixture)
    set_path(document, path, value)
    with pytest.raises(InvalidInputError) as error:
        load_stream(json.dumps(document).encode())
    assert error.value.code == "SCHEMA_VALIDATION_ERROR"


@pytest.mark.parametrize(("fixture", "path", "value", "inject"), ILLEGAL_VARIANTS)
def test_illegal_variant_rejected_by_programmatic_entry(fixture, path, value, inject):
    stream = inject(load_stream(FIXTURES / fixture))
    report = validate_stream(stream)
    assert (report.status, report.reason.code) == ("INVALID_INPUT", "SCHEMA_VALIDATION_ERROR")
    assert report.trace_summary == []


def test_sign_contradictory_deposit_rejected_by_cli(tmp_path):
    """R1-03 CLI reproduction: DEPOSIT -100 previously returned PASS."""
    document = fixture_document(CI_D)
    document["events"][0]["amount_minor"] = -100
    source = tmp_path / "deposit-negative.json"
    source.write_text(json.dumps(document))
    report_path = tmp_path / "report.json"
    assert main(["audit", str(source), "--report", str(report_path)]) == 2
    payload = json.loads(report_path.read_text())
    assert payload["status"] == "INVALID_INPUT"
    assert payload["reason"]["code"] == "SCHEMA_VALIDATION_ERROR"


# --- Published JSON Schema carries the kind/sign constraint -----------------

def published_events_validator() -> Draft202012Validator:
    schema = json.loads((ROOT / "schemas" / "events-v1.schema.json").read_text(encoding="utf-8"))
    return Draft202012Validator(schema)


@pytest.mark.parametrize(("index", "amount"), [(0, -100), (0, 0), (2, 100), (2, 0)])
def test_published_schema_rejects_sign_contradictory_adjustment(index, amount):
    document = fixture_document(CI_D)
    document["events"][index]["amount_minor"] = amount
    assert not published_events_validator().is_valid(document)


@pytest.mark.parametrize("amount", [-100, 0, 100])
def test_published_schema_accepts_other_with_any_sign(amount):
    document = fixture_document(CI_D)
    document["events"][0]["kind"] = "OTHER"
    document["events"][0]["amount_minor"] = amount
    assert published_events_validator().is_valid(document)


# --- Positive controls: contract-legal streams still pass ---------------------

def test_ci_a_and_ci_d_still_pass():
    for fixture in (CI_A, CI_D):
        assert validate_stream(load_stream(FIXTURES / fixture)).status == "PASS"


@pytest.mark.parametrize(("kind", "amount", "cash"), [
    ("DEPOSIT", 100, 1100),
    ("WITHDRAWAL", -100, 900),
    ("OTHER", -100, 900),
    ("OTHER", 100, 1100),
    ("OTHER", 0, 1000),
])
def test_sign_consistent_adjustments_pass(kind, amount, cash):
    source = event_stream([adjustment("a1", amount, kind), snapshot(cash, {})])
    assert validate_stream(source).status == "PASS"


def test_other_negative_amount_passes_through_json_loader():
    document = fixture_document(CI_D)
    document["events"][0]["kind"] = "OTHER"
    document["events"][0]["amount_minor"] = -100
    document["events"][1]["cash_minor"] = 10283
    document["events"][3]["cash_minor"] = 10083
    stream = load_stream(json.dumps(document).encode())
    assert validate_stream(stream).status == "PASS"


def test_zero_price_and_fractional_quantity_still_pass():
    # PriceString allows "0"; QuantityString allows fractions above zero.
    source = event_stream([
        order("o"), fill("f1", "o", "0.5", "0.00"), snapshot(1000, {"ABC": "0.5"}),
    ])
    assert validate_stream(source).status == "PASS"
