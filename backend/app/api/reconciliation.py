import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import ActiveConnection, CurrentUser, OwnedConnection, SessionDep
from app.integrations.llm import LLMClient, get_llm_client
from app.models.enums import MatchStatus, ReconStatus
from app.repositories import reconciliation as recon_repo
from app.repositories.reconciliation import PaymentMatchState
from app.schemas.ai import ExplainOut
from app.schemas.reconciliation import (
    AuditLogOut,
    AuditLogPage,
    InvoiceOut,
    InvoicePage,
    MatchOut,
    MatchPage,
    PaymentOut,
    PaymentPage,
    ReconcileOut,
    SummaryOut,
    SyncOut,
)
from app.services import explain as explain_service
from app.services import review as review_service
from app.services import summary as summary_service
from app.services.reconcile import reconcile_connection
from app.services.refresh import connection_lease
from app.services.sync import sync_connection

router = APIRouter(prefix="/connections/{connection_id}", tags=["reconciliation"])

LimitQ = Annotated[int, Query(ge=1, le=200)]
OffsetQ = Annotated[int, Query(ge=0)]


@router.get("/summary", response_model=SummaryOut)
async def get_summary(connection: OwnedConnection, session: SessionDep) -> SummaryOut:
    return await summary_service.build_summary(session, connection)


@router.get("/invoices", response_model=InvoicePage)
async def list_invoices(
    connection: OwnedConnection,
    session: SessionDep,
    recon_status: ReconStatus | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
    limit: LimitQ = 50,
    offset: OffsetQ = 0,
) -> InvoicePage:
    rows, total = await recon_repo.list_invoices_page(
        session,
        connection.id,
        recon_status=recon_status,
        search=search,
        limit=limit,
        offset=offset,
    )
    return InvoicePage(
        items=[InvoiceOut.from_row(inv, paid) for inv, paid in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/payments", response_model=PaymentPage)
async def list_payments(
    connection: OwnedConnection,
    session: SessionDep,
    match_state: PaymentMatchState | None = None,
    limit: LimitQ = 50,
    offset: OffsetQ = 0,
) -> PaymentPage:
    payments, total = await recon_repo.list_payments_page(
        session, connection.id, match_state=match_state, limit=limit, offset=offset
    )
    return PaymentPage(
        items=[PaymentOut.model_validate(p) for p in payments],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/matches", response_model=MatchPage)
async def list_matches(
    connection: OwnedConnection,
    session: SessionDep,
    status: MatchStatus | None = None,
    invoice_id: uuid.UUID | None = None,
    limit: LimitQ = 50,
    offset: OffsetQ = 0,
) -> MatchPage:
    rows, total = await recon_repo.list_matches_page(
        session,
        connection.id,
        status=status,
        invoice_id=invoice_id,
        limit=limit,
        offset=offset,
    )
    return MatchPage(
        items=[MatchOut.from_row(m, i, p) for m, i, p in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/matches/{match_id}/confirm", response_model=MatchOut)
async def confirm_match(
    match_id: uuid.UUID, connection: OwnedConnection, user: CurrentUser, session: SessionDep
) -> MatchOut:
    match, invoice, payment = await review_service.confirm_match(
        session, connection.id, match_id, user
    )
    return MatchOut.from_row(match, invoice, payment)


@router.post("/matches/{match_id}/reject", response_model=MatchOut)
async def reject_match(
    match_id: uuid.UUID, connection: OwnedConnection, user: CurrentUser, session: SessionDep
) -> MatchOut:
    match, invoice, payment = await review_service.reject_match(
        session, connection.id, match_id, user
    )
    return MatchOut.from_row(match, invoice, payment)


@router.get("/audit-log", response_model=AuditLogPage)
async def list_audit_log(
    connection: OwnedConnection,
    session: SessionDep,
    entity_type: Annotated[str | None, Query(max_length=50)] = None,
    entity_id: uuid.UUID | None = None,
    limit: LimitQ = 50,
    offset: OffsetQ = 0,
) -> AuditLogPage:
    rows, total = await recon_repo.list_audit_page(
        session,
        connection.id,
        entity_type=entity_type,
        entity_id=entity_id,
        limit=limit,
        offset=offset,
    )
    return AuditLogPage(
        items=[AuditLogOut.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/sync", response_model=SyncOut)
async def run_sync(
    connection: ActiveConnection,
    session: SessionDep,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
) -> SyncOut:
    async with connection_lease(connection.id):
        result = await sync_connection(session, connection.id, days=days)
        return SyncOut(invoices=result.invoices, payments=result.payments, refunds=result.refunds)


@router.post("/reconcile", response_model=ReconcileOut)
async def run_reconcile(connection: ActiveConnection, session: SessionDep) -> ReconcileOut:
    async with connection_lease(connection.id):
        result = await reconcile_connection(session, connection.id)
    return ReconcileOut(
        auto_confirmed=result.auto_confirmed,
        suggested=result.suggested,
        status_changes=result.status_changes,
        unmatched_payments=result.unmatched_payments,
    )


@router.post("/invoices/{invoice_id}/explain", response_model=ExplainOut)
async def explain_invoice(
    invoice_id: uuid.UUID,
    connection: OwnedConnection,
    session: SessionDep,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> ExplainOut:
    return await explain_service.explain_invoice(session, connection.id, invoice_id, llm)
