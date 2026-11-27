from decimal import Decimal

from app.models import AuditLog, Invoice, Match, Payment, PayPalConnection
from app.models.enums import MatchStatus, MatchType, ReconStatus
from app.repositories import reconciliation as recon_repo
from app.services.reconcile import reconcile_connection
from app.services.summary import build_summary


async def test_exact_match_is_confirmed_and_invoice_marked_paid(seed, session) -> None:
    conn = await seed.connection()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn)

    summary = await reconcile_connection(session, conn.id)

    assert (summary.auto_confirmed, summary.suggested) == (1, 0)
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.PAID
    assert (await seed.get(Payment, payment.id)).invoice_id == invoice.id
    [match] = await seed.rows(Match, Match.connection_id == conn.id)
    assert match.status == MatchStatus.CONFIRMED
    entries = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert {e.action for e in entries} == {"match.auto_confirmed", "invoice.status_changed"}


async def test_running_twice_changes_nothing(seed, session_factory) -> None:
    conn = await seed.connection()
    await seed.invoice(conn)
    await seed.payment(conn)

    async with session_factory() as s:
        await reconcile_connection(s, conn.id)
    async with session_factory() as s:
        second = await reconcile_connection(s, conn.id)

    assert (second.auto_confirmed, second.suggested, second.status_changes) == (0, 0, 0)
    assert len(await seed.rows(Match, Match.connection_id == conn.id)) == 1
    assert len(await seed.rows(AuditLog, AuditLog.connection_id == conn.id)) == 2


async def test_different_email_is_only_suggested(seed, session) -> None:
    conn = await seed.connection()
    invoice = await seed.invoice(conn, email="buyer@test.com")
    payment = await seed.payment(conn, email="someone.else@test.com")

    summary = await reconcile_connection(session, conn.id)

    assert (summary.auto_confirmed, summary.suggested) == (0, 1)
    [match] = await seed.rows(Match, Match.connection_id == conn.id)
    assert match.status == MatchStatus.SUGGESTED
    assert (await seed.get(Payment, payment.id)).invoice_id is None
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.EXCEPTION


async def test_rejected_pair_is_not_suggested_again(seed, session) -> None:
    conn = await seed.connection()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn, email="someone.else@test.com")
    await seed.match(conn, invoice, payment, status=MatchStatus.REJECTED)

    summary = await reconcile_connection(session, conn.id)

    assert summary.suggested == 0
    assert summary.unmatched_payments == 1
    assert len(await seed.rows(Match, Match.connection_id == conn.id)) == 1


async def test_refunds_reduce_paid_amount_until_fully_refunded(seed, session_factory) -> None:
    conn = await seed.connection()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn)
    await seed.match(
        conn, invoice, payment, status=MatchStatus.CONFIRMED, match_type=MatchType.EXACT
    )
    await seed.refund(conn, payment=payment, amount="4.00", external_id="REF-1")

    async with session_factory() as s:
        await reconcile_connection(s, conn.id)
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.PARTIAL

    async with session_factory() as s:
        rows, total = await recon_repo.list_invoices_page(
            s, conn.id, recon_status=None, search=None, limit=10, offset=0
        )
    assert total == 1
    assert rows[0][1] == Decimal("6.00")  # paid, net of the refund

    await seed.refund(conn, payment=payment, amount="6.00", external_id="REF-2")
    async with session_factory() as s:
        await reconcile_connection(s, conn.id)
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.REFUNDED


async def test_summary_nets_refunds_and_flags_unlinked_ones(seed, session) -> None:
    conn = await seed.connection()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn)
    await seed.match(
        conn, invoice, payment, status=MatchStatus.CONFIRMED, match_type=MatchType.EXACT
    )
    await seed.refund(conn, payment=payment, amount="4.00", external_id="REF-1")
    await seed.refund(conn, payment=None, amount="3.00", external_id="REF-2", original="NOT-SYNCED")

    summary = await build_summary(session, await seed.get(PayPalConnection, conn.id))

    [usd] = summary.totals
    assert usd.currency == "USD"
    assert usd.invoiced == Decimal("10.00")
    assert usd.outstanding == Decimal("0")
    assert usd.collected_gross == Decimal("6.00")
    assert usd.refunded == Decimal("4.00")
    assert usd.fees == Decimal("0.50")
    assert usd.collected_net == Decimal("5.50")
    assert summary.unlinked_refunds == 1
    assert summary.unmatched_payments == 0
    assert summary.pending_suggestions == 0
    assert summary.invoices_by_status["unpaid"] == 1
