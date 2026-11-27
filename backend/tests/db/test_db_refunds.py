from decimal import Decimal

from app.models import Refund
from app.repositories import refund as refund_repo


async def test_refunds_link_only_within_their_own_connection(seed, session) -> None:
    conn_a = await seed.connection()
    conn_b = await seed.connection()
    payment_a = await seed.payment(conn_a, external_id="PAY-1")
    await seed.payment(conn_b, external_id="PAY-1")  # same PayPal id, other connection
    linkable = await seed.refund(
        conn_a, payment=None, amount="2.00", external_id="REF-A", original="PAY-1"
    )
    orphan = await seed.refund(
        conn_a, payment=None, amount="1.00", external_id="REF-X", original="NOT-SYNCED"
    )

    linked = await refund_repo.link_to_payments(session, conn_a.id)
    await session.commit()

    assert linked == 1
    assert (await seed.get(Refund, linkable.id)).payment_id == payment_a.id
    assert (await seed.get(Refund, orphan.id)).payment_id is None
    assert await refund_repo.count_unlinked(session, conn_a.id) == 1


async def test_refunded_by_payment_sums_per_payment(seed, session) -> None:
    conn = await seed.connection()
    payment = await seed.payment(conn)
    await seed.refund(conn, payment=payment, amount="2.00", external_id="REF-1")
    await seed.refund(conn, payment=payment, amount="3.00", external_id="REF-2")

    totals = await refund_repo.refunded_by_payment(session, conn.id)

    assert totals == {payment.id: Decimal("5.00")}
