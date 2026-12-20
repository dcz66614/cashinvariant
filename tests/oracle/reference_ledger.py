"""Test-only accounting replay of plain wire dictionaries."""

from dataclasses import dataclass
from decimal import Context, Decimal, MAX_EMAX, MIN_EMIN, localcontext


@dataclass
class ReferenceState:
    cash_minor: int
    positions: dict[str, Decimal]
    fees_total_minor: int
    filled_qty_by_order: dict[str, Decimal]


def replay(stream: dict) -> ReferenceState:
    """Recompute balances in supplied sequence order without using snapshots."""
    account = stream["account"]
    exponent = account["currency_exponent"]
    rounding = account["rounding"]
    active_orders: dict[str, tuple[str, str]] = {}
    state = ReferenceState(
        cash_minor=account["opening_cash_minor"],
        positions={name: Decimal(qty) for name, qty in account["opening_positions"].items()},
        fees_total_minor=0,
        filled_qty_by_order={},
    )

    for event in stream["events"]:
        match event["type"]:
            case "ORDER_ACCEPTED":
                order_id = event["order_id"]
                active_orders[order_id] = (event["instrument"], event["side"])
                state.filled_qty_by_order[order_id] = Decimal(0)
            case "ORDER_REJECTED" | "ORDER_CANCELLED" | "ORDER_EXPIRED":
                active_orders.pop(event["order_id"], None)
            case "FILL":
                order_id = event["order_id"]
                instrument, side = active_orders[order_id]
                qty = Decimal(event["qty"])
                notional = _minor_units(qty, Decimal(event["price"]), exponent, rounding)
                state.filled_qty_by_order[order_id] = _quantity_sum(
                    state.filled_qty_by_order[order_id], qty
                )
                if side == "BUY":
                    state.cash_minor -= notional
                else:
                    state.cash_minor += notional
                    qty = qty.copy_negate()
                state.positions[instrument] = _quantity_sum(
                    state.positions.get(instrument, Decimal(0)), qty
                )
            case "FEE":
                amount = event["amount_minor"]
                state.cash_minor -= amount
                state.fees_total_minor += amount
            case "CASH_ADJUSTMENT":
                state.cash_minor += event["amount_minor"]
            case "ACCOUNT_SNAPSHOT":
                pass
            case unknown:
                raise ValueError(f"Unsupported event type {unknown!r}")
    return state


def _minor_units(qty: Decimal, price: Decimal, exponent: int, rounding: str) -> int:
    # Retain every coefficient digit until the explicit per-fill rounding.
    precision = len(qty.as_tuple().digits) + len(price.as_tuple().digits)
    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)):
        product = qty * price
        sign, digits, scale = product.as_tuple()
        minor = Decimal((sign, digits, scale + exponent))
        return int(minor.to_integral_value(rounding=rounding))


def _quantity_sum(left: Decimal, right: Decimal) -> Decimal:
    # Align both operands to the finer scale and allow one carry digit.
    scale = min(left.as_tuple().exponent, right.as_tuple().exponent)
    precision = max(left.adjusted(), right.adjusted()) - scale + 2
    with localcontext(Context(prec=precision, Emax=MAX_EMAX, Emin=MIN_EMIN)):
        return left + right
