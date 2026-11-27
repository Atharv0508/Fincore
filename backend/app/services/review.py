import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import AuditLog, Invoice, Match, Payment, User
from app.models.enums import ActorType, MatchStatus
from app.repositories import reconciliation as recon_repo
from app.services.matching.engine import SKIP_STATUSES
from app.services.matching.status import compute_recon_status

MatchRow = tuple[Match, Invoice, Payment | None]


async def _load(session: AsyncSession, connection_id: uuid.UUID, match_id: uuid.UUID) -> MatchRow:
    row = await recon_repo.get_match_row(session, connection_id, match_id)
    if row is None:
        raise NotFoundError("match not found")
    return row


def _audit_match(
    session: AsyncSession,
    connection_id: uuid.UUID,
    user: User,
    action: str,
    match: Match,
    before: MatchStatus,
) -> None:
    session.add(
        AuditLog(
            connection_id=connection_id,
            actor_type=ActorType.USER,
            actor_id=user.id,
            action=action,
            entity_type="match",
            entity_id=match.id,
            before={"status": before.value},
            after={
                "status": match.status.value,
                "invoice_id": str(match.invoice_id),
                "payment_id": str(match.payment_id),
            },
        )
    )


async def _refresh_invoice_status(
    session: AsyncSession, connection_id: uuid.UUID, invoice: Invoice, user: User
) -> None:
    if invoice.status in SKIP_STATUSES:
        return
    await session.flush()  # make the new match status visible to the queries below
    gross, refunded = await recon_repo.confirmed_totals(session, invoice.id)
    new_status, reason = compute_recon_status(
        invoice_amount=invoice.amount,
        paypal_status=invoice.status,
        confirmed_total=gross,
        refunded_total=refunded,
        has_pending=await recon_repo.has_suggested(session, invoice.id),
    )
    if new_status == invoice.recon_status:
        return
    session.add(
        AuditLog(
            connection_id=connection_id,
            actor_type=ActorType.USER,
            actor_id=user.id,
            action="invoice.status_changed",
            entity_type="invoice",
            entity_id=invoice.id,
            before={"recon_status": invoice.recon_status.value},
            after={"recon_status": new_status.value, "reason": reason},
        )
    )
    invoice.recon_status = new_status


async def confirm_match(
    session: AsyncSession, connection_id: uuid.UUID, match_id: uuid.UUID, user: User
) -> MatchRow:
    match, invoice, payment = await _load(session, connection_id, match_id)
    if match.status != MatchStatus.SUGGESTED:
        raise ConflictError(f"match is already {match.status.value}")
    if payment is None:
        raise BadRequestError("match has no payment")

    before = match.status
    match.status = MatchStatus.CONFIRMED
    match.decided_by = user.id
    payment.invoice_id = invoice.id
    _audit_match(session, connection_id, user, "match.confirmed", match, before)
    await _refresh_invoice_status(session, connection_id, invoice, user)
    await session.commit()
    return match, invoice, payment


async def reject_match(
    session: AsyncSession, connection_id: uuid.UUID, match_id: uuid.UUID, user: User
) -> MatchRow:
    """Rejects a suggestion, or undoes a confirmed match. The pair is never suggested again."""
    match, invoice, payment = await _load(session, connection_id, match_id)
    if match.status not in (MatchStatus.SUGGESTED, MatchStatus.CONFIRMED):
        raise ConflictError(f"match is already {match.status.value}")

    before = match.status
    match.status = MatchStatus.REJECTED
    match.decided_by = user.id
    if before == MatchStatus.CONFIRMED and payment is not None and payment.invoice_id == invoice.id:
        payment.invoice_id = None
    _audit_match(session, connection_id, user, "match.rejected", match, before)
    await _refresh_invoice_status(session, connection_id, invoice, user)
    await session.commit()
    return match, invoice, payment
