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
