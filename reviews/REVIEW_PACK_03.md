# REVIEW_PACK_03 — P052 CashInvariant 1.0.2 (T018 freeze source, verbatim)

Generated for the T018 re-freeze. Every file below is reproduced
verbatim from the freeze tree; the SHA-256 column is authoritative
and matches `release/RELEASE_MANIFEST.json` in source-release.zip.
Coverage rule and exclusions: see `reviews/PACK_INDEX.md`.

| File | Bytes | SHA-256 |
|---|---:|---|
| `src/cashinvariant/fixtures/CI-G-cash-update-dropped.json` | 1312 | `28e012be06d6addf06e48204d31c54e1ab0cde23ad1724a67341322db2ad0e70` |
| `src/cashinvariant/fixtures/CI-H-fee-overdraft.json` | 1314 | `67a0b441aa17d0a37f7b781dabd34d216663d3efdc2b36192f9be70a6d565343` |
| `src/cashinvariant/fixtures/CI-I-overfill.json` | 1285 | `e42994847bdd94d40ec64e4e8088bc983c7ecd0782fab17dd9776f198ec5c27d` |
| `src/cashinvariant/fixtures/CI-J-oversell.json` | 946 | `eea13a28261f52c83a7d4dea7488cc92cb932baccf2cadcc2ed9b2a2f62b0b92` |
| `src/cashinvariant/fixtures/CI-K-duplicate-fee.json` | 1724 | `22c0ad8f1d639ecfd79a127377cda69a9b8b53a43571492dc74c0598bb3a7d97` |
| `src/cashinvariant/fixtures/CI-L-missing-snapshot.json` | 1084 | `2dfb79c63406c2e524fbf881869776092134452ddb0da26bdc20c5cfeec1aebe` |
| `src/cashinvariant/fixtures/CI-M-duplicate-event-id.json` | 734 | `2ceda23aa70c701ac51966dace179bdc6829b1803e9a5fd1216a1e187ffa0394` |
| `src/cashinvariant/fixtures/CI-N-unknown-event-type.json` | 634 | `7d095cf401be37b955082e3e8636fecb7193c8dcc0c96e47f774c09a882ac20e` |
| `src/cashinvariant/invariants.py` | 23137 | `9c0a37e452558f8a077c3cfe2bdddb87f9797f2e6fa111c71b5a85c73a9342a1` |
| `src/cashinvariant/io.py` | 5274 | `c49aeabfc581c922084f8373a58901df466275799948b0f522fa293bbf14bb44` |
| `src/cashinvariant/ledger.py` | 6031 | `fbac19bdd6938e945047b78522664492ed13ca6f66dfe76a85b80b481f7741f4` |
| `src/cashinvariant/report.py` | 2245 | `9e86212f045119b8b2c92668d4e0ef8d7841a177c15f7db58153c25a729c3b6c` |
| `src/cashinvariant/schema.py` | 8547 | `17df0f9871d571776932677668fd207850c1c20de850803b56d6002a79e83d35` |

## `src/cashinvariant/fixtures/CI-G-cash-update-dropped.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-G",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 25000100,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "2500",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "100.00",
      "qty": "250",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 22500100,
      "event_id": "e3",
      "positions": {
        "ABC": "250"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "event_id": "e4",
      "fill_id": "f2",
      "order_id": "o1",
      "price": "100.01",
      "qty": "2250",
      "seq": 4,
      "type": "FILL"
    },
    {
      "cash_minor": 22500100,
      "event_id": "e5",
      "positions": {
        "ABC": "2500"
      },
      "seq": 5,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-H-fee-overdraft.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-H",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 105,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "1",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "1.00",
      "qty": "1",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 5,
      "event_id": "e3",
      "positions": {
        "ABC": "1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "amount_minor": 6,
      "currency": "USD",
      "event_id": "e4",
      "fee_id": "fee1",
      "fill_id": "f1",
      "seq": 4,
      "type": "FEE"
    },
    {
      "cash_minor": -1,
      "event_id": "e5",
      "fees_total_minor": 6,
      "positions": {
        "ABC": "1"
      },
      "seq": 5,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-I-overfill.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-I",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "2",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "2.00",
      "qty": "1",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 10183,
      "event_id": "e3",
      "positions": {
        "ABC": "1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "event_id": "e4",
      "fill_id": "f2",
      "order_id": "o1",
      "price": "2.00",
      "qty": "2",
      "seq": 4,
      "type": "FILL"
    },
    {
      "cash_minor": 9783,
      "event_id": "e5",
      "positions": {
        "ABC": "3"
      },
      "seq": 5,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-J-oversell.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-J",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {
      "ABC": "1"
    },
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "2",
      "seq": 1,
      "side": "SELL",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "3.00",
      "qty": "2",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 10983,
      "event_id": "e3",
      "positions": {
        "ABC": "-1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-K-duplicate-fee.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-K",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "1",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "2.00",
      "qty": "1",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 10183,
      "event_id": "e3",
      "positions": {
        "ABC": "1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "amount_minor": 3,
      "currency": "USD",
      "event_id": "e4",
      "fee_id": "fee1",
      "fill_id": "f1",
      "seq": 4,
      "type": "FEE"
    },
    {
      "cash_minor": 10180,
      "event_id": "e5",
      "fees_total_minor": 3,
      "positions": {
        "ABC": "1"
      },
      "seq": 5,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "amount_minor": 3,
      "currency": "USD",
      "event_id": "e6",
      "fee_id": "fee1",
      "fill_id": "f1",
      "seq": 6,
      "type": "FEE"
    },
    {
      "cash_minor": 10177,
      "event_id": "e7",
      "fees_total_minor": 6,
      "positions": {
        "ABC": "1"
      },
      "seq": 7,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-L-missing-snapshot.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-L",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "2",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "event_id": "e2",
      "fill_id": "f1",
      "order_id": "o1",
      "price": "2.00",
      "qty": "1",
      "seq": 2,
      "type": "FILL"
    },
    {
      "cash_minor": 10183,
      "event_id": "e3",
      "positions": {
        "ABC": "1"
      },
      "seq": 3,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    },
    {
      "event_id": "e4",
      "fill_id": "f2",
      "order_id": "o1",
      "price": "2.00",
      "qty": "1",
      "seq": 4,
      "type": "FILL"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-M-duplicate-event-id.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-M",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "instrument": "ABC",
      "order_id": "o1",
      "qty": "1",
      "seq": 1,
      "side": "BUY",
      "type": "ORDER_ACCEPTED"
    },
    {
      "cash_minor": 10383,
      "event_id": "e1",
      "positions": {},
      "seq": 2,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/fixtures/CI-N-unknown-event-type.json`

````
{
  "account": {
    "account_id": "SYNTH-CI-N",
    "currency": "USD",
    "currency_exponent": 2,
    "mode": "CASH_LONG_ONLY",
    "opening_cash_minor": 10383,
    "opening_positions": {},
    "rounding": "ROUND_HALF_EVEN"
  },
  "coverage": {
    "complete": true,
    "snapshot_policy": "after_each_financial_event"
  },
  "events": [
    {
      "event_id": "e1",
      "seq": 1,
      "type": "MARK"
    },
    {
      "cash_minor": 10383,
      "event_id": "e2",
      "positions": {},
      "seq": 2,
      "source_kind": "engine_reported",
      "type": "ACCOUNT_SNAPSHOT"
    }
  ],
  "schema": "cashinvariant.events/v1"
}
````

## `src/cashinvariant/invariants.py`

````
"""Check the ten ledger invariants and construct cash-flow control entries."""

from dataclasses import dataclass
from decimal import Decimal
import re
from typing import Literal, Sequence, get_args

from .ledger import FINANCIAL_TYPES, TraceStep
from .schema import (
    AccountHeader, AccountSnapshot, CashAdjustment, Coverage, Event, EventBase,
    EventStream, Fee, Fill, InvariantId, OrderAccepted, OrderCancelled,
    OrderEvent, OrderExpired, OrderRejected, ReportReason, Violation,
    ViolationCode,
)

_CURRENCY_PATTERN = re.compile(r"[A-Z]{3}")
_DECIMAL_PATTERN = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
# QuantityString / PriceString from schema.py, anchored by fullmatch below.
_QUANTITY_PATTERN = re.compile(r"(?=[0-9.]*[1-9])[0-9]+(?:\.[0-9]+)?")
_PRICE_PATTERN = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_SNAPSHOT_KINDS = ("engine_reported", "engine_calculated", "exporter_normalized")
_ROUNDINGS = ("ROUND_HALF_EVEN", "ROUND_HALF_UP")
_POLICIES = ("after_each_financial_event", "end_of_stream", "none")
_ADJUSTMENT_KINDS = ("DEPOSIT", "WITHDRAWAL", "OTHER")


def seq_label(seq: object) -> str:
    """Render a sequence for a message without stringifying an unbounded int."""
    if type(seq) is int:
        if abs(seq) <= 10**30:
            return str(seq)
        return f"<seq beyond 10^30 ({abs(seq).bit_length()} bits)>"
    return "<invalid seq>"


def id_label(event_id: object) -> str:
    """Render an identifier for a message, clipped to a bounded length."""
    if isinstance(event_id, str):
        return event_id if len(event_id) <= 64 else event_id[:61] + "..."
    return "<invalid id>"


def _is_identifier(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _is_quantity(value: object) -> bool:
    return isinstance(value, str) and _QUANTITY_PATTERN.fullmatch(value) is not None


def _is_price(value: object) -> bool:
    return isinstance(value, str) and _PRICE_PATTERN.fullmatch(value) is not None


def _valid_positions(value: object) -> bool:
    return isinstance(value, dict) and all(
        _is_identifier(instrument)
        and isinstance(qty, str)
        and _DECIMAL_PATTERN.fullmatch(qty) is not None
        for instrument, qty in value.items()
    )


def structural_reason(stream: EventStream) -> ReportReason | None:
    """Reject programmatic streams that violate the v1 field contract.

    Streams built through the schema models always pass; this mirrors
    every field constraint in schema.py by hand so the in-process API
    enforces the same contract as the JSON loader against values
    injected past model validation (for example via
    ``model_copy(update=...)``), without re-validating the whole stream
    through Pydantic on the hot path (ADR-004). The per-event ``type``
    literal is the one constraint enforced elsewhere: identity_error
    rejects a mismatched type as UNKNOWN_EVENT_TYPE, matching the
    loader. Magnitude bounds are checked separately by the caller.

    Total by construction (R2-01): every attribute is read through
    ``getattr`` with a default, so a stream assembled with
    ``model_construct`` and missing fields (no ``events``, an event
    without ``kind``, a header without ``currency_exponent``) yields a
    structured rejection instead of raising AttributeError.
    """
    def reject(detail: str) -> ReportReason:
        return ReportReason(
            code="SCHEMA_VALIDATION_ERROR",
            message=f"Stream violates the v1 field contract: {detail}",
        )

    if not isinstance(stream, EventStream):
        return reject("stream is not an EventStream")
    if getattr(stream, "schema_version", None) != "cashinvariant.events/v1":
        return reject("schema is not cashinvariant.events/v1")
    account = getattr(stream, "account", None)
    coverage = getattr(stream, "coverage", None)
    events = getattr(stream, "events", None)
    if not isinstance(account, AccountHeader) or not isinstance(coverage, Coverage):
        return reject("account or coverage is not a schema model")
    if not isinstance(events, list):
        return reject("events is not a list")
    if not _is_identifier(getattr(account, "account_id", None)):
        return reject("account_id is not a nonempty string")
    if getattr(account, "mode", None) != "CASH_LONG_ONLY":
        return reject("mode is not CASH_LONG_ONLY")
    currency = getattr(account, "currency", None)
    if not isinstance(currency, str) or _CURRENCY_PATTERN.fullmatch(currency) is None:
        return reject("currency is not a three-letter code")
    exponent = getattr(account, "currency_exponent", None)
    if type(exponent) is not int or not 0 <= exponent <= 18:
        return reject("currency_exponent is not an integer in 0..18")
    if getattr(account, "rounding", None) not in _ROUNDINGS:
        return reject("rounding is not a supported mode")
    if type(getattr(account, "opening_cash_minor", None)) is not int:
        return reject("opening_cash_minor is not an integer")
    if not _valid_positions(getattr(account, "opening_positions", None)):
        return reject("opening_positions is not a map of decimal strings")
    if type(getattr(coverage, "complete", None)) is not bool or getattr(coverage, "snapshot_policy", None) not in _POLICIES:
        return reject("coverage is not a supported policy declaration")
    for event in events:
        if not isinstance(event, EventBase):
            return reject("an event is not a schema event")
        event_id = getattr(event, "event_id", None)
        if not _is_identifier(event_id):
            return reject("an event has no nonempty string event_id")
        if type(getattr(event, "seq", None)) is not int:
            return reject(f"event {id_label(event_id)} has a non-integer seq")
        if isinstance(event, OrderEvent) and not _is_identifier(getattr(event, "order_id", None)):
            return reject(f"event {id_label(event_id)} has no nonempty string order_id")
        if isinstance(event, OrderAccepted):
            if getattr(event, "side", None) not in ("BUY", "SELL") or not _is_identifier(getattr(event, "instrument", None)):
                return reject(f"event {id_label(event_id)} has an unsupported side or instrument")
            if not _is_quantity(getattr(event, "qty", None)):
                return reject(f"event {id_label(event_id)} has a qty outside the v1 quantity contract")
        elif isinstance(event, Fill):
            if not _is_identifier(getattr(event, "fill_id", None)):
                return reject(f"event {id_label(event_id)} has no nonempty string fill_id")
            if not _is_quantity(getattr(event, "qty", None)) or not _is_price(getattr(event, "price", None)):
                return reject(f"event {id_label(event_id)} has a qty or price outside the v1 contract")
        elif isinstance(event, Fee):
            if not _is_identifier(getattr(event, "fee_id", None)) or not _is_identifier(getattr(event, "fill_id", None)):
                return reject(f"event {id_label(event_id)} has an invalid fee or fill id")
            if type(getattr(event, "amount_minor", None)) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer amount_minor")
            fee_currency = getattr(event, "currency", None)
            if not isinstance(fee_currency, str) or _CURRENCY_PATTERN.fullmatch(fee_currency) is None:
                return reject(f"event {id_label(event_id)} has an invalid currency")
        elif isinstance(event, CashAdjustment):
            if not _is_identifier(getattr(event, "adjustment_id", None)):
                return reject(f"event {id_label(event_id)} has no nonempty string adjustment_id")
            amount = getattr(event, "amount_minor", None)
            if type(amount) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer amount_minor")
            kind = getattr(event, "kind", None)
            if kind not in _ADJUSTMENT_KINDS:
                return reject(f"event {id_label(event_id)} has an unsupported adjustment kind")
            if kind == "DEPOSIT" and amount <= 0:
                return reject(f"event {id_label(event_id)} is a DEPOSIT without a positive amount_minor")
            if kind == "WITHDRAWAL" and amount >= 0:
                return reject(f"event {id_label(event_id)} is a WITHDRAWAL without a negative amount_minor")
        elif isinstance(event, AccountSnapshot):
            if type(getattr(event, "cash_minor", None)) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer cash_minor")
            fees_total = getattr(event, "fees_total_minor", None)
            if fees_total is not None and type(fees_total) is not int:
                return reject(f"event {id_label(event_id)} has a non-integer fees_total_minor")
            if not _valid_positions(getattr(event, "positions", None)):
                return reject(f"event {id_label(event_id)} has invalid positions")
            if getattr(event, "source_kind", None) not in _SNAPSHOT_KINDS:
                return reject(f"event {id_label(event_id)} has an unsupported source_kind")
    return None


CODES: dict[InvariantId, ViolationCode] = {
    "INV-01": "EVENT_IDENTITY_OR_ORDER",
    "INV-02": "INVALID_ORDER_REFERENCE",
    "INV-03": "OVERFILL",
    "INV-04": "CASH_MISMATCH",
    "INV-05": "POSITION_MISMATCH",
    "INV-06": "CASH_LIMIT_BREACH",
    "INV-07": "POSITION_LIMIT_BREACH",
    "INV-08": "INVALID_FEE_ASSOCIATION",
    "INV-09": "UNBALANCED_ENTRY",
    "INV-10": "SNAPSHOT_COVERAGE_GAP",
}
EVENT_CLASSES = {
    get_args(model.model_fields["type"].annotation)[0]: model
    for model in get_args(get_args(Event)[0])
}


@dataclass(frozen=True, slots=True)
class ControlEntry:
    seq: int
    event_id: str
    debit_account: str
    credit_account: str
    debit_minor: int
    credit_minor: int


@dataclass(frozen=True, slots=True)
class InvariantResult:
    invariant_id: InvariantId
    status: Literal["PASS", "FAIL", "INCOMPLETE", "NOT_EVALUATED"]
    first_violation: Violation | None = None
    trigger_count: int = 0
    first_seq: int | None = None


@dataclass(slots=True)
class InvariantEvaluation:
    results: list[InvariantResult]
    control_entries: list[ControlEntry]
    coverage_reason: ReportReason | None = None
    coverage_seq: int | None = None


def _violation(invariant_id: InvariantId, event: EventBase | ControlEntry, related=None, code: ViolationCode | None = None, **details) -> Violation:
    return Violation(
        seq=event.seq, event_id=event.event_id, invariant_id=invariant_id,
        code=CODES[invariant_id] if code is None else code,
        related_event_ids=[event.event_id] if related is None else related,
        **details,
    )


def identity_error(stream: EventStream) -> tuple[Violation, ReportReason] | None:
    """Check supplied ordering and identity before any stateful replay."""
    seen: set[str] = set()
    seen_orders: set[str] = set()
    seen_fills: set[str] = set()
    seen_adjustments: set[str] = set()
    previous = None
    for event in stream.events:
        event_type = getattr(event, "type", None)
        if not isinstance(event_type, str) or EVENT_CLASSES.get(event_type) is not type(event):
            code, message = "UNKNOWN_EVENT_TYPE", "Unsupported event type"
        elif event.event_id in seen:
            code, message = "DUPLICATE_EVENT_ID", "Duplicate event ID"
        elif previous is not None and event.seq <= previous:
            code, message = "NON_INCREASING_SEQ", "Event sequence did not increase"
        elif isinstance(event, OrderAccepted) and event.order_id in seen_orders:
            code, message = "DUPLICATE_ORDER_ID", "Repeated ORDER_ACCEPTED for order ID"
        elif isinstance(event, Fill) and event.fill_id in seen_fills:
            code, message = "DUPLICATE_FILL_ID", "Duplicate fill ID"
        elif isinstance(event, CashAdjustment) and event.adjustment_id in seen_adjustments:
            code, message = "DUPLICATE_ADJUSTMENT_ID", "Duplicate adjustment ID"
        else:
            seen.add(event.event_id)
            if isinstance(event, (OrderAccepted, OrderRejected, OrderCancelled, OrderExpired, Fill)):
                seen_orders.add(event.order_id)
            if isinstance(event, Fill):
                seen_fills.add(event.fill_id)
            if isinstance(event, CashAdjustment):
                seen_adjustments.add(event.adjustment_id)
            previous = event.seq
            continue
        return _violation("INV-01", event), ReportReason(
            code=code, message=f"{message} at seq {seq_label(event.seq)}"
        )
    return None


def control_entries(stream: EventStream, trace: Sequence[TraceStep]) -> list[ControlEntry]:
    entries = []
    for event, step in zip(stream.events, trace, strict=True):
        if isinstance(event, Fill) and step.fill.notional_minor is not None:
            debit, credit = "TRADE_CLEARING", "CASH"
            amount = step.fill.notional_minor
            if step.order_before.side == "SELL":
                debit, credit = credit, debit
        elif isinstance(event, Fee):
            debit, credit, amount = "FEE_EXPENSE", "CASH", event.amount_minor
        elif isinstance(event, CashAdjustment):
            debit, credit, amount = "CASH", "EXTERNAL_FUNDING", event.amount_minor
        else:
            continue
        if amount < 0:
            debit, credit, amount = credit, debit, -amount
        entries.append(ControlEntry(event.seq, event.event_id, debit, credit, amount, amount))
    return entries


def position_strings(positions: dict[str, Decimal]) -> dict[str, str]:
    return {instrument: format(qty, "f") for instrument, qty in positions.items()}


def positions_match(expected: dict[str, Decimal], observed: dict[str, str]) -> bool:
    """An omitted instrument and an explicitly flat instrument are equivalent."""
    return (
        {name: qty for name, qty in expected.items() if qty}
        == {name: qty for name, text in observed.items() if (qty := Decimal(text))}
    )


def _coverage_reason(stream: EventStream) -> tuple[ReportReason | None, int | None]:
    """Return the INV-10 coverage gap, if any, and the first uncovered seq."""
    if not stream.coverage.complete:
        return ReportReason(code="STREAM_DECLARED_INCOMPLETE", message="Coverage declares a partial stream"), None

    policy = stream.coverage.snapshot_policy
    events = stream.events
    if policy == "none":
        # ADR-002: PASS requires a snapshot at or after the last financial event.
        last_financial = last_snapshot = None
        for index, event in enumerate(events):
            if isinstance(event, FINANCIAL_TYPES):
                last_financial = index
            elif isinstance(event, AccountSnapshot):
                last_snapshot = index
        if last_snapshot is None:
            seq = events[last_financial].seq if last_financial is not None else None
            return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message="Stream contains no account snapshot"), seq
        if last_financial is not None and last_snapshot < last_financial:
            event = events[last_financial]
            return ReportReason(
                code="SNAPSHOT_COVERAGE_GAP",
                message=(
                    f"Missing snapshot at or after last financial event "
                    f"{id_label(event.event_id)} at seq {seq_label(event.seq)}"
                ),
            ), event.seq
        return None, None

    if policy == "end_of_stream" and events and isinstance(events[-1], AccountSnapshot):
        return None, None

    pending = None
    has_snapshot = False
    for event in events:
        if isinstance(event, AccountSnapshot):
            pending = None
            has_snapshot = True
        elif policy == "after_each_financial_event" and isinstance(event, FINANCIAL_TYPES):
            if pending is not None:
                break
            pending = event
    last_financial_seq = next(
        (event.seq for event in reversed(events) if isinstance(event, FINANCIAL_TYPES)), None
    )
    if pending is not None:
        message = (
            f"Missing snapshot after financial event {id_label(pending.event_id)} "
            f"at seq {seq_label(pending.seq)}"
        )
        return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message=message), pending.seq
    if not has_snapshot:
        return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message="Stream contains no account snapshot"), last_financial_seq
    if policy == "end_of_stream" and not isinstance(events[-1], AccountSnapshot):
        seq = last_financial_seq if last_financial_seq is not None else events[-1].seq
        return ReportReason(code="SNAPSHOT_COVERAGE_GAP", message="Stream must end with an account snapshot"), seq
    return None, None


def unavailable_results(violation: Violation | None = None) -> list[InvariantResult]:
    return [
        InvariantResult(invariant_id, "FAIL", violation, trigger_count=1, first_seq=violation.seq)
        if violation is not None and invariant_id == violation.invariant_id
        else InvariantResult(invariant_id, "NOT_EVALUATED")
        for invariant_id in CODES
    ]


def evaluate_invariants(stream: EventStream, trace: Sequence[TraceStep]) -> InvariantEvaluation:
    if structural_reason(stream) is not None:
        return InvariantEvaluation(unavailable_results(), [])
    identity = identity_error(stream)
    if identity is not None:
        return InvariantEvaluation(unavailable_results(identity[0]), [])
    return _evaluate_invariants(stream, trace)


def _evaluate_invariants(stream: EventStream, trace: Sequence[TraceStep]) -> InvariantEvaluation:
    """Evaluate an identity-checked stream and its replay trace."""
    currency = stream.account.currency
    failures: dict[InvariantId, Violation] = {}
    counts: dict[InvariantId, int] = dict.fromkeys(CODES, 0)
    order_events: dict[str, list[str]] = {}
    fill_events: dict[str, str] = {}
    fee_events: dict[str, str] = {}
    financial_ids: list[str] = []
    previous_positions = None

    def record(invariant_id: InvariantId, violation: Violation) -> None:
        counts[invariant_id] += 1
        failures.setdefault(invariant_id, violation)

    for event, step in zip(stream.events, trace, strict=True):
        related = [event.event_id]
        if isinstance(event, FINANCIAL_TYPES):
            financial_ids.append(event.event_id)
        if isinstance(event, OrderAccepted):
            order_events[event.order_id] = related
        elif isinstance(event, (OrderRejected, OrderCancelled, OrderExpired, Fill)):
            related = order_events.setdefault(event.order_id, [])
            related.append(event.event_id)

        if isinstance(event, Fill):
            before, after = step.order_before, step.order_after
            if (
                before is None or before.accepted_qty is None
                or before.status in {"REJECTED", "CANCELLED", "EXPIRED"}
            ):
                record("INV-02", _violation("INV-02", event, related.copy()))
            if after is not None and after.accepted_qty is not None and after.filled_qty > after.accepted_qty:
                record("INV-03", _violation(
                    "INV-03", event, related.copy(), expected_qty=format(after.accepted_qty, "f"),
                    observed_qty=format(after.filled_qty, "f"),
                ))
            fill_events[event.fill_id] = event.event_id
        elif isinstance(event, Fee):
            previous_fee = fee_events.get(event.fee_id)
            fill_event = fill_events.get(event.fill_id)
            related = [event_id for event_id in (fill_event, previous_fee, event.event_id) if event_id is not None]
            if fill_event is None or previous_fee is not None or event.currency != currency:
                record("INV-08", _violation("INV-08", event, related, currency=currency))
            fee_events.setdefault(event.fee_id, event.event_id)
        elif isinstance(event, AccountSnapshot):
            if event.cash_minor != step.cash_minor:
                record("INV-04", _violation(
                    "INV-04", event, expected_cash_minor=step.cash_minor,
                    observed_cash_minor=event.cash_minor, currency=currency,
                ))
            if not positions_match(step.positions, event.positions):
                record("INV-05", _violation(
                    "INV-05", event, expected_positions=position_strings(step.positions),
                    observed_positions=event.positions,
                ))
            # ADR-001: a supplied cumulative fee total that contradicts the
            # shadow ledger is an INV-08 failure, not a passing observation.
            if event.fees_total_minor is not None and event.fees_total_minor != step.fees_total_minor:
                record("INV-08", _violation(
                    "INV-08", event, [*financial_ids, event.event_id], code="FEE_TOTAL_MISMATCH",
                    expected_fees_total_minor=step.fees_total_minor,
                    observed_fees_total_minor=event.fees_total_minor, currency=currency,
                ))
            if (
                event.cash_minor == step.cash_minor
                and positions_match(step.positions, event.positions)
                and (event.fees_total_minor is None or event.fees_total_minor == step.fees_total_minor)
            ):
                financial_ids.clear()

        if step.cash_delta_minor and step.cash_minor < 0:
            record("INV-06", _violation(
                "INV-06", event, related.copy(), expected_cash_minor=step.cash_minor, currency=currency,
            ))
        # Replay reuses each positions dict until the next position update.
        if step.positions is not previous_positions:
            previous_positions = step.positions
            if any(qty < 0 for qty in step.positions.values()):
                record("INV-07", _violation(
                    "INV-07", event, related.copy(), expected_positions=position_strings(step.positions),
                ))

    entries = control_entries(stream, trace)
    for entry in entries:
        if entry.debit_minor != entry.credit_minor:
            record("INV-09", _violation("INV-09", entry))

    coverage, coverage_seq = _coverage_reason(stream)
    if coverage is not None:
        counts["INV-10"] = 1
    results = []
    for invariant_id in CODES:
        if invariant_id in failures:
            violation = failures[invariant_id]
            results.append(InvariantResult(
                invariant_id, "FAIL", violation, trigger_count=counts[invariant_id], first_seq=violation.seq,
            ))
        elif invariant_id == "INV-10" and coverage is not None:
            results.append(InvariantResult(
                invariant_id, "INCOMPLETE", trigger_count=counts[invariant_id], first_seq=coverage_seq,
            ))
        else:
            results.append(InvariantResult(invariant_id, "PASS", trigger_count=counts[invariant_id]))
    return InvariantEvaluation(results, entries, coverage, coverage_seq)
````

## `src/cashinvariant/io.py`

````
"""Read and validate a local cashinvariant.events/v1 document."""

import hashlib
import json
from os import PathLike
from pathlib import Path
from typing import Literal

from pydantic import ValidationError

from cashinvariant.schema import (
    CashAdjustment, EventStream, Fill, InputErrorCode, OrderAccepted, OrderEvent,
)

MAX_INPUT_BYTES = 10 * 1024 * 1024
MAX_EVENTS = 100_000


class InvalidInputError(ValueError):
    """A loader failure suitable for an INVALID_INPUT report."""

    status: Literal["INVALID_INPUT"] = "INVALID_INPUT"

    def __init__(self, code: InputErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.input_sha256: str | None = None


def load_stream(path_or_bytes: str | PathLike[str] | bytes) -> EventStream:
    """Parse raw bytes or a local path, raising InvalidInputError on failure."""
    if isinstance(path_or_bytes, bytes):
        raw = path_or_bytes
    else:
        try:
            with Path(path_or_bytes).open("rb") as source:
                raw = source.read(MAX_INPUT_BYTES + 1)
        except (OSError, ValueError) as exc:
            raise InvalidInputError("INPUT_READ_ERROR", "Could not read input path") from exc

    if len(raw) > MAX_INPUT_BYTES:
        raise InvalidInputError("INPUT_TOO_LARGE", "Input exceeds 10 MiB")

    digest = hashlib.sha256(raw).hexdigest()
    try:
        stream = _parse_stream(raw)
    except InvalidInputError as exc:
        exc.input_sha256 = digest
        raise
    stream._input_sha256 = digest
    return stream


def _parse_stream(raw: bytes) -> EventStream:
    try:
        document = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InvalidInputError("INVALID_UTF8", f"Invalid UTF-8 at byte {exc.start}") from exc

    try:
        data = json.loads(
            document,
            object_pairs_hook=_unique_members,
            parse_float=_reject_non_integer,
            parse_constant=_reject_non_integer,
            parse_int=_parse_integer,
        )
    except json.JSONDecodeError as exc:
        raise InvalidInputError("INVALID_JSON", f"{exc.msg} at character {exc.pos}") from exc
    except RecursionError as exc:
        raise InvalidInputError("INVALID_JSON", "JSON nesting exceeds decoder limit") from exc

    if isinstance(data, dict):
        events = data.get("events")
        if isinstance(events, list) and len(events) > MAX_EVENTS:
            raise InvalidInputError("TOO_MANY_EVENTS", "Input exceeds 100,000 events")

    try:
        stream = EventStream.model_validate(data)
    except ValidationError as exc:
        for error in exc.errors(include_url=False, include_context=False, include_input=False):
            if error["type"] == "union_tag_invalid" and error["loc"][:1] == ("events",):
                raise InvalidInputError(
                    "UNKNOWN_EVENT_TYPE", f"Unsupported event type at index {error['loc'][1]}"
                ) from exc
        raise InvalidInputError(
            "SCHEMA_VALIDATION_ERROR", "Input does not match cashinvariant.events/v1"
        ) from exc

    seen_ids: set[str] = set()
    seen_orders: set[str] = set()
    seen_fills: set[str] = set()
    seen_adjustments: set[str] = set()
    previous_seq: int | None = None
    for index, event in enumerate(stream.events):
        if event.event_id in seen_ids:
            raise InvalidInputError("DUPLICATE_EVENT_ID", f"Duplicate event ID at index {index}")
        if previous_seq is not None and event.seq <= previous_seq:
            raise InvalidInputError(
                "NON_INCREASING_SEQ", f"Event sequence did not increase at index {index}"
            )
        if isinstance(event, OrderAccepted) and event.order_id in seen_orders:
            raise InvalidInputError(
                "DUPLICATE_ORDER_ID", f"Repeated ORDER_ACCEPTED for order ID at index {index}"
            )
        if isinstance(event, Fill) and event.fill_id in seen_fills:
            raise InvalidInputError("DUPLICATE_FILL_ID", f"Duplicate fill ID at index {index}")
        if isinstance(event, CashAdjustment) and event.adjustment_id in seen_adjustments:
            raise InvalidInputError(
                "DUPLICATE_ADJUSTMENT_ID", f"Duplicate adjustment ID at index {index}"
            )
        seen_ids.add(event.event_id)
        if isinstance(event, OrderEvent):
            seen_orders.add(event.order_id)
        if isinstance(event, Fill):
            seen_fills.add(event.fill_id)
        if isinstance(event, CashAdjustment):
            seen_adjustments.add(event.adjustment_id)
        previous_seq = event.seq
    return stream


def _unique_members(pairs: list[tuple[str, object]]) -> dict[str, object]:
    members: dict[str, object] = {}
    for key, value in pairs:
        if key in members:
            raise InvalidInputError("DUPLICATE_JSON_KEY", "Duplicate JSON object member")
        members[key] = value
    return members


def _reject_non_integer(_token: str) -> None:
    raise InvalidInputError("INVALID_NUMBER", "Expected an integer JSON number")


def _parse_integer(token: str) -> int:
    try:
        return int(token)
    except ValueError as exc:
        raise InvalidInputError("INVALID_NUMBER", "Integer exceeds decoder limit") from exc
````

## `src/cashinvariant/ledger.py`

````
"""Replay normalized events into the shadow cash and quantity ledgers."""

from dataclasses import dataclass, replace
from decimal import Context, Decimal, MAX_EMAX, MIN_EMIN, Rounded, localcontext
from functools import lru_cache
from typing import Literal

from .schema import (
    CashAdjustment, EventStream, Fee, Fill, OrderAccepted, OrderCancelled,
    OrderExpired, OrderRejected,
)


FINANCIAL_TYPES = (Fill, Fee, CashAdjustment)
ZERO = Decimal(0)


@dataclass(frozen=True, slots=True)
class OrderState:
    status: str
    accepted_qty: Decimal | None = None
    side: Literal["BUY", "SELL"] | None = None
    instrument: str | None = None
    filled_qty: Decimal = ZERO

    @property
    def remaining_qty(self) -> Decimal | None:
        if self.accepted_qty is None:
            return None
        return _add_quantity(self.accepted_qty, self.filled_qty.copy_negate())


@dataclass(frozen=True, slots=True)
class FillRecord:
    seq: int
    event_id: str
    order_id: str
    qty: Decimal
    price: Decimal
    notional_minor: int | None


@dataclass(frozen=True, slots=True)
class TraceStep:
    seq: int
    event_id: str
    cash_minor: int
    positions: dict[str, Decimal]
    fees_total_minor: int
    cash_delta_minor: int | None = None
    order_before: OrderState | None = None
    order_after: OrderState | None = None
    fill: FillRecord | None = None


@dataclass(slots=True)
class LedgerState:
    cash_minor: int
    positions: dict[str, Decimal]
    orders: dict[str, OrderState]
    fills: dict[str, FillRecord]
    fees_total_minor: int


@dataclass(slots=True)
class ReplayResult:
    state: LedgerState
    trace: list[TraceStep]


def _notional(qty: Decimal, price: Decimal, exponent: int, rounding: str) -> int:
    precision = len(qty.as_tuple().digits) + len(price.as_tuple().digits)
    # Multiplication and scaling must be exact before rounding to minor units.
    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)) as context:
        minor = (qty * price).scaleb(exponent)
        context.prec = max(1, minor.adjusted() + 2)
        return int(minor.quantize(Decimal(1), rounding=rounding))


def _add_quantity(left: Decimal, right: Decimal) -> Decimal:
    scale = min(left.as_tuple().exponent, right.as_tuple().exponent)
    precision = max(left.adjusted(), right.adjusted()) - scale + 2
    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)):
        return left + right


def replay(stream: EventStream) -> ReplayResult:
    """Reduce the supplied sequence without sorting or consuming snapshot values."""
    account = stream.account
    cash = account.opening_cash_minor
    positions = {instrument: Decimal(qty) for instrument, qty in account.opening_positions.items()}
    orders: dict[str, OrderState] = {}
    fills: dict[str, FillRecord] = {}
    fees = 0
    trace: list[TraceStep] = []
    exponent, rounding = account.currency_exponent, account.rounding
    quantity_context = Context(prec=28, Emax=MAX_EMAX, Emin=MIN_EMIN)
    # Trap even loss of trailing zeros so the fast path preserves Decimal scale.
    quantity_context.traps[Rounded] = True

    def add_quantity(left: Decimal, right: Decimal) -> Decimal:
        try:
            return quantity_context.add(left, right)
        except Rounded:
            return _add_quantity(left, right)

    @lru_cache(maxsize=256)
    def trade_amounts(qty_text: str, price_text: str) -> tuple[Decimal, Decimal, int]:
        # Key on the source strings so equal decimals of different scales stay distinct.
        qty, price = Decimal(qty_text), Decimal(price_text)
        return qty, price, _notional(qty, price, exponent, rounding)

    for event in stream.events:
        before = after = None
        fill = None
        cash_delta = None
        if isinstance(event, OrderAccepted):
            before = orders.get(event.order_id)
            after = OrderState("ACCEPTED", Decimal(event.qty), event.side, event.instrument)
        elif isinstance(event, (OrderRejected, OrderCancelled, OrderExpired)):
            before = orders.get(event.order_id)
            after = replace(before or OrderState("UNACCEPTED"), status=event.type.removeprefix("ORDER_"))
        elif isinstance(event, Fill):
            before = after = orders.get(event.order_id)
            if before is not None and before.side is not None and before.instrument is not None:
                qty, price, notional = trade_amounts(event.qty, event.price)
                is_buy = before.side == "BUY"
                cash_delta = -notional if is_buy else notional
                qty_delta = qty if is_buy else qty.copy_negate()
                positions = positions.copy()
                positions[before.instrument] = add_quantity(
                    positions.get(before.instrument, ZERO), qty_delta
                )
                filled_qty = add_quantity(before.filled_qty, qty)
                status = before.status
                if status in {"ACCEPTED", "PARTIALLY_FILLED", "FILLED"}:
                    status = "PARTIALLY_FILLED" if filled_qty < before.accepted_qty else "FILLED"
                after = OrderState(status, before.accepted_qty, before.side, before.instrument, filled_qty)
            else:
                qty, price, notional = Decimal(event.qty), Decimal(event.price), None
            fill = FillRecord(event.seq, event.event_id, event.order_id, qty, price, notional)
            fills[event.fill_id] = fill
        elif isinstance(event, Fee):
            cash_delta = -event.amount_minor
            fees += event.amount_minor
        elif isinstance(event, CashAdjustment):
            cash_delta = event.amount_minor

        if after is not None:
            orders[event.order_id] = after
        if cash_delta is not None:
            cash += cash_delta
        trace.append(TraceStep(event.seq, event.event_id, cash, positions, fees, cash_delta, before, after, fill))

    return ReplayResult(LedgerState(cash, positions.copy(), orders, fills, fees), trace)
````

## `src/cashinvariant/report.py`

````
"""The in-memory audit report and its frozen v1 JSON representation."""

import json

from pydantic import Field

from .invariants import InvariantResult
from .schema import AuditReport as WireAuditReport
from .schema import EventBase, Positions, SnapshotSource, WireModel


class TraceSummaryRow(EventBase):
    event_type: str
    expected_cash_minor: int
    expected_positions: Positions
    expected_fees_total_minor: int
    observed_cash_minor: int | None = None
    observed_positions: Positions | None = None
    observed_fees_total_minor: int | None = None
    source_kind: SnapshotSource | None = None
    cash_delta_minor: int | None = None
    order_id: str | None = None
    order_side: str | None = None
    order_instrument: str | None = None
    order_qty: str | None = None
    fill_id: str | None = None
    fill_qty: str | None = None
    fill_price: str | None = None
    fill_notional_minor: int | None = None
    fee_id: str | None = None
    fee_amount_minor: int | None = None
    position_change: dict[str, str] = Field(default_factory=dict)


class AuditTotals(WireModel):
    cash_minor: int
    positions: Positions
    fees_total_minor: int


class AuditReport(WireAuditReport):
    """Result of validation, including details for in-process consumers."""

    invariant_results: list[InvariantResult]
    trace_summary: list[TraceSummaryRow]
    totals: AuditTotals | None = None


def serialize_report(report: WireAuditReport) -> str:
    """Validate and serialize the report fields defined by cashinvariant.report/v1."""
    payload = report.model_dump(
        include=set(WireAuditReport.model_fields) - {"invariant_results"}, exclude_defaults=True
    )
    results = getattr(report, "invariant_results", None)
    if results is not None:
        payload["invariant_results"] = [
            {
                "invariant_id": result.invariant_id,
                "status": result.status,
                "trigger_count": result.trigger_count,
                "first_seq": result.first_seq,
            }
            for result in results
        ]
    validated = WireAuditReport.model_validate(payload)
    return json.dumps(validated.model_dump(exclude_defaults=True), sort_keys=True, separators=(",", ":"))
````

## `src/cashinvariant/schema.py`

````
"""Frozen wire models for cashinvariant.events/v1 and cashinvariant.report/v1."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator


EventSchemaVersion = Literal["cashinvariant.events/v1"]
ReportSchemaVersion = Literal["cashinvariant.report/v1"]
Currency = Annotated[str, Field(pattern=r"^[A-Z]{3}$(?![\s\S])")]
Identifier = Annotated[str, Field(min_length=1)]
# The final assertion also rejects a trailing newline under ECMAScript regex rules.
DecimalString = Annotated[str, Field(pattern=r"^-?[0-9]+(?:\.[0-9]+)?$(?![\s\S])")]
PriceString = Annotated[str, Field(pattern=r"^[0-9]+(?:\.[0-9]+)?$(?![\s\S])")]
QuantityString = Annotated[
    str, Field(pattern=r"^(?=[0-9.]*[1-9])[0-9]+(?:\.[0-9]+)?$(?![\s\S])")
]
Positions = dict[Identifier, DecimalString]
Rounding = Literal["ROUND_HALF_EVEN", "ROUND_HALF_UP"]
SnapshotPolicy = Literal["after_each_financial_event", "end_of_stream", "none"]
SnapshotSource = Literal["engine_reported", "engine_calculated", "exporter_normalized"]
ReportStatus = Literal["PASS", "FAIL", "INCOMPLETE", "INVALID_INPUT"]
InputErrorCode = Literal[
    "INPUT_READ_ERROR", "INPUT_TOO_LARGE", "INVALID_UTF8", "INVALID_JSON",
    "DUPLICATE_JSON_KEY", "INVALID_NUMBER", "SCHEMA_VALIDATION_ERROR",
    "TOO_MANY_EVENTS", "UNKNOWN_EVENT_TYPE", "DUPLICATE_EVENT_ID",
    "NON_INCREASING_SEQ", "DUPLICATE_ORDER_ID", "DUPLICATE_FILL_ID",
    "DUPLICATE_ADJUSTMENT_ID", "NUMERIC_RANGE_EXCEEDED",
]
IncompleteCode = Literal["STREAM_DECLARED_INCOMPLETE", "SNAPSHOT_COVERAGE_GAP"]
ViolationCode = Literal[
    "EVENT_IDENTITY_OR_ORDER", "INVALID_ORDER_REFERENCE", "OVERFILL",
    "CASH_MISMATCH", "POSITION_MISMATCH", "CASH_LIMIT_BREACH",
    "POSITION_LIMIT_BREACH", "INVALID_FEE_ASSOCIATION", "UNBALANCED_ENTRY",
    "SNAPSHOT_COVERAGE_GAP", "FEE_TOTAL_MISMATCH",
]
InvariantId = Literal[
    "INV-01", "INV-02", "INV-03", "INV-04", "INV-05",
    "INV-06", "INV-07", "INV-08", "INV-09", "INV-10",
]


class WireModel(BaseModel):
    model_config = ConfigDict(
        strict=True, extra="forbid", regex_engine="python-re", serialize_by_alias=True
    )


class AccountHeader(WireModel):
    account_id: Identifier
    mode: Literal["CASH_LONG_ONLY"]
    currency: Currency
    currency_exponent: Annotated[int, Field(ge=0, le=18)]
    rounding: Rounding
    opening_cash_minor: int
    opening_positions: Positions


class Coverage(WireModel):
    complete: bool
    snapshot_policy: SnapshotPolicy


class EventBase(WireModel):
    seq: int
    event_id: Identifier


class OrderEvent(EventBase):
    order_id: Identifier


class OrderAccepted(OrderEvent):
    type: Literal["ORDER_ACCEPTED"]
    side: Literal["BUY", "SELL"]
    instrument: Identifier
    qty: QuantityString


class OrderRejected(OrderEvent):
    type: Literal["ORDER_REJECTED"]


class OrderCancelled(OrderEvent):
    type: Literal["ORDER_CANCELLED"]


class OrderExpired(OrderEvent):
    type: Literal["ORDER_EXPIRED"]


class Fill(OrderEvent):
    type: Literal["FILL"]
    fill_id: Identifier
    qty: QuantityString
    price: PriceString


class Fee(EventBase):
    type: Literal["FEE"]
    fee_id: Identifier
    fill_id: Identifier
    amount_minor: int
    currency: Currency


class CashAdjustment(EventBase):
    # PROJECT_BOOK §7.4: deposits are positive, withdrawals negative.
    # OTHER keeps the signed convention without a sign restriction.
    model_config = ConfigDict(json_schema_extra={
        "allOf": [
            {
                "if": {"properties": {"kind": {"const": "DEPOSIT"}}},
                "then": {"properties": {"amount_minor": {"exclusiveMinimum": 0}}},
            },
            {
                "if": {"properties": {"kind": {"const": "WITHDRAWAL"}}},
                "then": {"properties": {"amount_minor": {"exclusiveMaximum": 0}}},
            },
        ],
    })

    type: Literal["CASH_ADJUSTMENT"]
    adjustment_id: Identifier
    amount_minor: int
    kind: Literal["DEPOSIT", "WITHDRAWAL", "OTHER"]

    @model_validator(mode="after")
    def require_kind_sign(self) -> "CashAdjustment":
        if self.kind == "DEPOSIT" and self.amount_minor <= 0:
            raise ValueError("DEPOSIT requires a positive amount_minor")
        if self.kind == "WITHDRAWAL" and self.amount_minor >= 0:
            raise ValueError("WITHDRAWAL requires a negative amount_minor")
        return self


class AccountSnapshot(EventBase):
    type: Literal["ACCOUNT_SNAPSHOT"]
    cash_minor: int
    positions: Positions
    source_kind: SnapshotSource
    fees_total_minor: int | None = None


Event = Annotated[
    OrderAccepted | OrderRejected | OrderCancelled | OrderExpired
    | Fill | Fee | CashAdjustment | AccountSnapshot,
    Field(discriminator="type"),
]


class EventStream(WireModel):
    schema_version: EventSchemaVersion = Field(alias="schema")
    account: AccountHeader
    coverage: Coverage
    events: list[Event]
    _input_sha256: str | None = PrivateAttr(default=None)

    @property
    def input_sha256(self) -> str | None:
        """SHA-256 of the original bytes, available on streams returned by the loader."""
        return self._input_sha256


class Violation(EventBase):
    invariant_id: InvariantId
    code: ViolationCode
    related_event_ids: list[Identifier]
    expected_cash_minor: int | None = None
    observed_cash_minor: int | None = None
    expected_positions: Positions | None = None
    observed_positions: Positions | None = None
    expected_fees_total_minor: int | None = None
    observed_fees_total_minor: int | None = None
    expected_qty: DecimalString | None = None
    observed_qty: DecimalString | None = None
    currency: Currency | None = None


class StateMismatch(EventBase):
    causal_event_ids: list[Identifier]
    expected_cash_minor: int | None = None
    observed_cash_minor: int | None = None
    delta_minor: int | None = None
    currency: Currency | None = None
    expected_positions: Positions | None = None
    observed_positions: Positions | None = None
    expected_fees_total_minor: int | None = None
    observed_fees_total_minor: int | None = None
    source_kind: SnapshotSource | None = None


class ReportReason(WireModel):
    code: InputErrorCode | IncompleteCode
    message: Identifier


class SnapshotEvidence(WireModel):
    """Provenance qualification for the snapshots in a report (ADR-003)."""

    source_kinds: list[SnapshotSource]
    independent_external_proof: bool
    # FIX-P052-08: additive field; reports written before it default to
    # False and remain readable. True when a snapshot (any source_kind)
    # sits after the last financial event.
    covering_snapshot_present: bool = False


class InvariantSummary(WireModel):
    """Wire summary of one invariant evaluation (ADR-003)."""

    invariant_id: InvariantId
    status: Literal["PASS", "FAIL", "INCOMPLETE", "NOT_EVALUATED"]
    trigger_count: Annotated[int, Field(ge=0)]
    first_seq: int | None


class AuditReport(WireModel):
    model_config = ConfigDict(json_schema_extra={
        "allOf": [
            {
                "if": {"properties": {"status": {"const": status}}},
                "then": {
                    "required": ["reason"],
                    "properties": {
                        "reason": {"type": "object", "properties": {"code": {"enum": codes}}}
                    },
                },
            }
            for status, codes in [
                ("INVALID_INPUT", list(InputErrorCode.__args__)),
                ("INCOMPLETE", list(IncompleteCode.__args__)),
            ]
        ],
    })

    schema_version: ReportSchemaVersion = Field(alias="schema")
    status: ReportStatus
    input_sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$(?![\s\S])")] | None
    event_count: Annotated[int, Field(ge=0)]
    first_violation: Violation | None = None
    first_state_mismatch: StateMismatch | None = None
    reason: ReportReason | None = None
    snapshot_evidence: SnapshotEvidence | None = None
    invariant_results: list[InvariantSummary] | None = None

    @model_validator(mode="after")
    def require_status_reason(self) -> "AuditReport":
        if self.status == "INVALID_INPUT":
            codes = InputErrorCode.__args__
        elif self.status == "INCOMPLETE":
            codes = IncompleteCode.__args__
        else:
            return self
        if self.reason is None or self.reason.code not in codes:
            raise ValueError(f"{self.status} requires a reason with a matching code")
        return self
````
