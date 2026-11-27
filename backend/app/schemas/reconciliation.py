import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Self

from pydantic import BaseModel, ConfigDict

from app.models import Invoice, Match, Payment
from app.models.enums import ActorType, MatchStatus, MatchType, ReconStatus


class InvoiceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    external_id: str
    invoice_number: str | None
    customer_name: str | None
    customer_email: str | None
    amount: Decimal
    currency: str
    status: str  # PayPal's status
    recon_status: ReconStatus
    issued_at: datetime | None
    due_at: datetime | None
    paid_amount: Decimal = Decimal("0")  # sum of CONFIRMED matched payments

    @classmethod
    def from_row(cls, invoice: Invoice, paid_amount: Decimal) -> Self:
        return cls.model_validate(invoice).model_copy(update={"paid_amount": paid_amount})


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    external_id: str
    invoice_id: uuid.UUID | None
    gross_amount: Decimal
    fee_amount: Decimal
    net_amount: Decimal
    currency: str
    status: str
    payer_email: str | None
    paid_at: datetime | None


class InvoiceBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    invoice_number: str | None
    customer_name: str | None
    customer_email: str | None
    amount: Decimal
    currency: str
    issued_at: datetime | None


class PaymentBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    external_id: str
    gross_amount: Decimal
    currency: str
    payer_email: str | None
    paid_at: datetime | None


class MatchOut(BaseModel):
    id: uuid.UUID
    status: MatchStatus
    match_type: MatchType
    confidence: Decimal
    reason: str | None
    decided_by: uuid.UUID | None
    created_at: datetime
    invoice: InvoiceBrief
    payment: PaymentBrief | None

    @classmethod
    def from_row(cls, match: Match, invoice: Invoice, payment: Payment | None) -> Self:
        return cls(
            id=match.id,
            status=match.status,
            match_type=match.match_type,
            confidence=match.confidence,
            reason=match.reason,
            decided_by=match.decided_by,
            created_at=match.created_at,
            invoice=InvoiceBrief.model_validate(invoice),
            payment=PaymentBrief.model_validate(payment) if payment is not None else None,
        )


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_type: ActorType
    actor_id: uuid.UUID | None
    action: str
    entity_type: str
    entity_id: uuid.UUID | None
    before: dict[str, Any] | None
    after: dict[str, Any] | None
    created_at: datetime


class PageMeta(BaseModel):
    total: int
    limit: int
    offset: int


class InvoicePage(PageMeta):
    items: list[InvoiceOut]


class PaymentPage(PageMeta):
    items: list[PaymentOut]


class MatchPage(PageMeta):
    items: list[MatchOut]


class AuditLogPage(PageMeta):
    items: list[AuditLogOut]


class CurrencyTotals(BaseModel):
    currency: str
    invoiced: Decimal
    outstanding: Decimal
    collected_gross: Decimal
    fees: Decimal
    collected_net: Decimal
    refunded: Decimal


class SummaryOut(BaseModel):
    invoices_by_status: dict[str, int]
    pending_suggestions: int
    unmatched_payments: int
    totals: list[CurrencyTotals]
    last_synced_at: datetime | None
    unlinked_refunds: int


class SyncOut(BaseModel):
    invoices: int
    payments: int
    refunds: int = 0


class ReconcileOut(BaseModel):
    auto_confirmed: int
    suggested: int
    status_changes: int
    unmatched_payments: int
