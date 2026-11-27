"""Inspect a connection's PayPal webhook setup and PayPal's own record of events.

docker compose exec api python -m scripts.webhook_doctor <connection_id>
docker compose exec api python -m scripts.webhook_doctor <connection_id> --resend <event_id>
"""

import argparse
import asyncio
import uuid

import httpx
from sqlalchemy import func, select

from app.core.database import async_session
from app.core.security import decrypt_secret
from app.integrations.paypal.client import PayPalAPIError, PayPalClient
from app.integrations.paypal.diagnostics import diagnose
from app.models import PayPalConnection, RawEvent
from app.models.enums import EventSource


async def main(connection_id: uuid.UUID, resend: str | None) -> int:
    async with async_session() as session:
        connection = await session.get(PayPalConnection, connection_id)
        if connection is None:
            print("connection not found")
            return 2
        stored_count = (
            await session.execute(
                select(func.count())
                .select_from(RawEvent)
                .where(
                    RawEvent.connection_id == connection.id,
                    RawEvent.source == EventSource.WEBHOOK,
                )
            )
        ).scalar_one()
        client_id = connection.client_id
        secret = decrypt_secret(connection.client_secret_encrypted)
        environment = connection.environment
        stored_webhook_id = connection.webhook_id

    try:
        async with PayPalClient(client_id, secret, environment) as client:
            if resend:
                if not stored_webhook_id:
                    print("no webhook_id stored on this connection")
                    return 2
                await client.resend_webhook_event(resend, stored_webhook_id)
                print(f"Asked PayPal to resend {resend} to {stored_webhook_id}.")
                print("Now check http://127.0.0.1:4040 (ngrok) and the raw_events table.")
                return 0
            webhooks = await client.list_webhooks()
            events = await client.list_webhook_events(page_size=20)
    except (PayPalAPIError, httpx.HTTPError) as exc:
        print(f"PayPal request failed: {exc}")
        return 1

    print(f"Environment: {environment.value}")
    print(f"Stored webhook_id: {stored_webhook_id or '(none)'}")
    print(f"Webhook events stored in our database: {stored_count}\n")

    print(f"Webhooks registered with PayPal for this app: {len(webhooks)}")
    for w in webhooks:
        names = ", ".join(str(t.get("name")) for t in w.get("event_types", [])) or "(none)"
        mark = "   <-- stored on this connection" if w.get("id") == stored_webhook_id else ""
        print(f"  {w.get('id')}  {w.get('url')}{mark}")
        print(f"      events: {names}")

    print(f"\nEvents PayPal has recorded (newest first, up to 20): {len(events)}")
    for e in events[:10]:
        print(f"  {e.get('create_time')}  {e.get('event_type')}  {e.get('id')}")

    problems = diagnose(
        connection_id=connection_id,
        stored_webhook_id=stored_webhook_id,
        webhooks=webhooks,
        events=events,
    )
    print()
    if problems:
        print("Findings:")
        for number, problem in enumerate(problems, start=1):
            print(f"  {number}. {problem}")
    else:
        print("Setup looks correct.")
        if events and stored_count == 0:
            print(
                "PayPal has events but none reached us. Try --resend <event_id> to test delivery."
            )
    return 1 if problems else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("connection_id", type=uuid.UUID)
    parser.add_argument("--resend", metavar="EVENT_ID")
    args = parser.parse_args()
    raise SystemExit(asyncio.run(main(args.connection_id, args.resend)))
