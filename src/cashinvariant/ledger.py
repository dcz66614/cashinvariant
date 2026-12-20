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
