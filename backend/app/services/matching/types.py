import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.models.enums import MatchType


@dataclass(frozen=True)
class InvoiceData:
    id: uuid.UUID
    amount: Decimal
    currency: str
    customer_email: str | None
    issued_at: datetime | None
    paypal_status: str


@dataclass(frozen=True)
class PaymentData:
    id: uuid.UUID
    amount: Decimal  # gross
    currency: str
    payer_email: str | None
    paid_at: datetime | None
    linked_invoice_id: uuid.UUID | None


@dataclass(frozen=True)
class Proposal:
    invoice_id: uuid.UUID
    payment_id: uuid.UUID
    match_type: MatchType
    confidence: Decimal
    reason: str
    auto_confirm: bool
