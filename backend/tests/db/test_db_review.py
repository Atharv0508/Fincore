import uuid

import pytest

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import AuditLog, Invoice, Match, Payment
from app.models.enums import ActorType, MatchStatus, MatchType, ReconStatus
from app.services import review


async def test_confirm_marks_match_payment_and_invoice(seed, session) -> None:
    conn = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn, email="someone.else@test.com")
    match = await seed.match(conn, invoice, payment)

    await review.confirm_match(session, conn.id, match.id, user)

    saved = await seed.get(Match, match.id)
    assert (saved.status, saved.decided_by) == (MatchStatus.CONFIRMED, user.id)
    assert (await seed.get(Payment, payment.id)).invoice_id == invoice.id
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.PAID
    entries = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert {e.action for e in entries} == {"match.confirmed", "invoice.status_changed"}
    assert {e.actor_type for e in entries} == {ActorType.USER}
    assert {e.actor_id for e in entries} == {user.id}


async def test_confirming_twice_is_a_conflict(seed, session) -> None:
    conn = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn, email="someone.else@test.com")
    match = await seed.match(conn, invoice, payment)

    await review.confirm_match(session, conn.id, match.id, user)
    with pytest.raises(ConflictError):
        await review.confirm_match(session, conn.id, match.id, user)


async def test_rejecting_a_suggestion_keeps_the_invoice_unpaid(seed, session) -> None:
    conn = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(conn)
    payment = await seed.payment(conn, email="someone.else@test.com")
    match = await seed.match(conn, invoice, payment)

    await review.reject_match(session, conn.id, match.id, user)

    assert (await seed.get(Match, match.id)).status == MatchStatus.REJECTED
    assert (await seed.get(Payment, payment.id)).invoice_id is None
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.UNPAID
    entries = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert {e.action for e in entries} == {"match.rejected"}


async def test_rejecting_a_confirmed_match_undoes_it(seed, session) -> None:
    conn = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(conn, recon=ReconStatus.PAID)
    payment = await seed.payment(conn, invoice=invoice)
    match = await seed.match(
        conn, invoice, payment, status=MatchStatus.CONFIRMED, match_type=MatchType.EXACT
    )

    await review.reject_match(session, conn.id, match.id, user)

    assert (await seed.get(Match, match.id)).status == MatchStatus.REJECTED
    assert (await seed.get(Payment, payment.id)).invoice_id is None
    assert (await seed.get(Invoice, invoice.id)).recon_status == ReconStatus.UNPAID
    entries = await seed.rows(AuditLog, AuditLog.connection_id == conn.id)
    assert {e.action for e in entries} == {"match.rejected", "invoice.status_changed"}

    with pytest.raises(ConflictError):  # a rejected match cannot be rejected again
        await review.reject_match(session, conn.id, match.id, user)


async def test_matches_of_another_connection_are_invisible(seed, session) -> None:
    mine = await seed.connection()
    theirs = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(theirs)
    payment = await seed.payment(theirs)
    match = await seed.match(theirs, invoice, payment)

    with pytest.raises(NotFoundError):
        await review.confirm_match(session, mine.id, match.id, user)
    with pytest.raises(NotFoundError):
        await review.reject_match(session, mine.id, match.id, user)
    with pytest.raises(NotFoundError):
        await review.confirm_match(session, mine.id, uuid.uuid4(), user)
    assert (await seed.get(Match, match.id)).status == MatchStatus.SUGGESTED


async def test_confirming_a_match_without_a_payment_is_rejected(seed, session) -> None:
    conn = await seed.connection()
    user = await seed.user()
    invoice = await seed.invoice(conn)
    match = await seed.match(conn, invoice, None)

    with pytest.raises(BadRequestError):
        await review.confirm_match(session, conn.id, match.id, user)
