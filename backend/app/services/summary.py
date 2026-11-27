from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PayPalConnection
from app.models.enums import MatchStatus, ReconStatus
from app.repositories import reconciliation as recon_repo
from app.repositories import refund as refund_repo
from app.schemas.reconciliation import CurrencyTotals, SummaryOut
from app.services.matching.engine import SKIP_STATUSES

ZERO = Decimal("0")


async def build_summary(session: AsyncSession, connection: PayPalConnection) -> SummaryOut:
    cid = connection.id
    counts = await recon_repo.invoice_counts(session, cid, SKIP_STATUSES)
    invoiced = await recon_repo.invoiced_and_outstanding(session, cid, SKIP_STATUSES)
    collected = await recon_repo.collected_by_currency(session, cid)

    totals = []
    for currency in sorted(set(invoiced) | set(collected)):  # never mix currencies
        inv, outstanding = invoiced.get(currency, (ZERO, ZERO))
        gross, fees, net, refunded = collected.get(currency, (ZERO, ZERO, ZERO, ZERO))
        totals.append(
            CurrencyTotals(
                currency=currency,
                invoiced=inv,
                outstanding=outstanding,
                collected_gross=gross,
                refunded=refunded,
                fees=fees,
                collected_net=net,
            )
        )

    return SummaryOut(
        invoices_by_status={s.value: counts.get(s, 0) for s in ReconStatus},
        pending_suggestions=await recon_repo.count_matches(session, cid, MatchStatus.SUGGESTED),
        unmatched_payments=await recon_repo.count_payments(session, cid, "unmatched"),
        unlinked_refunds=await refund_repo.count_unlinked(session, cid),
        totals=totals,
        last_synced_at=connection.last_synced_at,
    )
