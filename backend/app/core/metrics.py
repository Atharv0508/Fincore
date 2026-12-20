from typing import Any

from opentelemetry import metrics

meter = metrics.get_meter("fincore")

RECONCILE_MATCHES = meter.create_counter(
    "fincore.reconcile.matches", unit="1", description="Matches produced by reconcile runs"
)
RECONCILE_STATUS_CHANGES = meter.create_counter(
    "fincore.reconcile.status_changes", unit="1", description="Invoice status changes"
)
SYNC_ITEMS = meter.create_counter(
    "fincore.sync.items", unit="1", description="Items pulled from PayPal"
)
CHAT_REQUESTS = meter.create_counter(
    "fincore.chat.requests", unit="1", description="Assistant requests answered"
)
CHAT_TOOL_CALLS = meter.create_counter(
    "fincore.chat.tool_calls", unit="1", description="Tools the assistant called"
)
CHAT_PROPOSALS = meter.create_counter(
    "fincore.chat.proposals", unit="1", description="Actions the assistant proposed"
)
RATE_LIMITED = meter.create_counter(
    "fincore.rate_limited", unit="1", description="Requests rejected by a rate limit"
)
EMAILS = meter.create_counter("fincore.emails", unit="1", description="Emails sent or failed")
EXPORTS = meter.create_counter("fincore.exports", unit="1", description="Report exports emailed")
AUTH_EVENTS = meter.create_counter(
    "fincore.auth.events", unit="1", description="Sign-in and sign-up attempts"
)


def record_reconcile(result: Any) -> None:
    RECONCILE_MATCHES.add(result.auto_confirmed, {"outcome": "auto_confirmed"})
    RECONCILE_MATCHES.add(result.suggested, {"outcome": "suggested"})
    RECONCILE_STATUS_CHANGES.add(result.status_changes)


def record_sync(result: Any) -> None:
    SYNC_ITEMS.add(result.invoices, {"kind": "invoices"})
    SYNC_ITEMS.add(result.payments, {"kind": "payments"})
    SYNC_ITEMS.add(getattr(result, "refunds", 0), {"kind": "refunds"})


def record_chat(result: Any) -> None:
    CHAT_REQUESTS.add(1)
    CHAT_TOOL_CALLS.add(len(result.tool_calls))
    CHAT_PROPOSALS.add(len(result.proposals))
