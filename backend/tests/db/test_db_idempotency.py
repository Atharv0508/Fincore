from decimal import Decimal

from sqlalchemy import update

from app.models import Invoice, RawEvent
from app.models.enums import EventSource, ReconStatus
from app.repositories import raw_event as raw_event_repo
from app.repositories.upsert import upsert_by_external_id


async def test_raw_event_is_stored_once(seed, session) -> None:
    conn = await seed.connection()
    event = {
        "connection_id": conn.id,
        "source": EventSource.WEBHOOK,
        "event_type": "INVOICING.INVOICE.PAID",
        "external_id": "EV-1",
        "payload": {"a": 1},
        "signature_verified": True,
    }

    assert await raw_event_repo.insert_if_new(session, **event) is True
    await session.commit()
    assert await raw_event_repo.insert_if_new(session, **event) is False
    await session.commit()
    assert len(await seed.rows(RawEvent, RawEvent.connection_id == conn.id)) == 1

    # the same id from a different source is a different event
    assert await raw_event_repo.insert_if_new(session, **{**event, "source": EventSource.SYNC})
    await session.commit()
    assert len(await seed.rows(RawEvent, RawEvent.connection_id == conn.id)) == 2


async def test_upsert_updates_fields_but_keeps_reconciliation_status(seed, session) -> None:
    conn = await seed.connection()
    values = {
        "external_id": "INV2-1",
        "invoice_number": "0001",
        "amount": Decimal("10.00"),
        "currency": "USD",
        "status": "SENT",
    }

    first_id = await upsert_by_external_id(session, Invoice, conn.id, values)
    await session.commit()
    await session.execute(
        update(Invoice).where(Invoice.id == first_id).values(recon_status=ReconStatus.PAID)
    )
    await session.commit()

    changed = {**values, "amount": Decimal("12.00"), "status": "PAID"}
    second_id = await upsert_by_external_id(session, Invoice, conn.id, changed)
    await session.commit()

    assert second_id == first_id
    invoice = await seed.get(Invoice, first_id)
    assert invoice.amount == Decimal("12.00")
    assert invoice.status == "PAID"
    assert invoice.recon_status == ReconStatus.PAID  # a re-sync never undoes a decision
    assert len(await seed.rows(Invoice, Invoice.connection_id == conn.id)) == 1
