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
