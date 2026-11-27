import uuid
from collections.abc import Mapping, Sequence
from typing import Any


def diagnose(
    *,
    connection_id: uuid.UUID,
    stored_webhook_id: str | None,
    webhooks: Sequence[Mapping[str, Any]],
    events: Sequence[Mapping[str, Any]],
) -> list[str]:
    """Returns human-readable problems; an empty list means the setup looks right."""
    problems: list[str] = []
    expected_suffix = f"/webhooks/paypal/{connection_id}"

    if not webhooks:
        problems.append(
            "This PayPal app has no webhook registered. Add one under Apps & Credentials > "
            "your sandbox app > Webhooks."
        )
    elif not stored_webhook_id:
        problems.append(
            "No webhook_id is stored on this connection. Set it with "
            "PATCH /connections/{id} using one of the ids listed above."
        )
    else:
        mine = next((w for w in webhooks if w.get("id") == stored_webhook_id), None)
        if mine is None:
            problems.append(
                "The stored webhook_id does not belong to this PayPal app. Signature checks "
                "will fail. Store the id of a webhook listed above."
            )
        else:
            url = str(mine.get("url", ""))
            if not url.startswith("https://"):
                problems.append(f"The registered webhook URL is not https: {url}")
            if not url.endswith(expected_suffix):
                problems.append(
                    f"The registered webhook URL ({url}) does not end with {expected_suffix}."
                )
            if not mine.get("event_types"):
                problems.append("The webhook has no event types selected.")

    if not events:
        problems.append(
            "PayPal has recorded no webhook events for this app. Events only exist for activity "
            "on the sandbox business account that owns this app, so create and pay the invoice "
            "with that exact account."
        )
    return problems
