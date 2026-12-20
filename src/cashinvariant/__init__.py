"""CashInvariant: independent cash-position conservation validator.

CashInvariant replays a normalized ``cashinvariant.events/v1`` event stream
(orders, partial fills, fees, cash adjustments and account snapshots) in a
shadow ledger and compares the recomputed cash and position state against
the snapshots reported by the trading engine. It reports ``PASS``, ``FAIL``,
``INCOMPLETE`` or ``INVALID_INPUT`` together with the first event that
violates a conservation invariant.

Specification: PROJECT_BOOK.md 1.0.2 (P052, SPEC_FROZEN; CONTRACT_AMENDMENT_1.0.2).

"""

from .diagnostics import validate_stream
from .report import AuditReport

__version__ = "1.0.2"

__all__ = ["AuditReport", "__version__", "validate_stream"]
