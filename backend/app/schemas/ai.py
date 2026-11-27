import enum
import uuid
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import ReconStatus


class Cause(enum.StrEnum):
    PAYMENT_NOT_SYNCED = "payment_not_synced"
    PAYMENT_NOT_FOUND = "payment_not_found"
    UNDERPAID = "underpaid"
    OVERPAID = "overpaid"
    EMAIL_MISMATCH = "email_mismatch"
    DUPLICATE_PAYMENT = "duplicate_payment"
    NEEDS_REVIEW = "needs_review"
    UNKNOWN = "unknown"
    REFUNDED = "refunded"


class ActionType(enum.StrEnum):
    CONFIRM_MATCH = "confirm_match"
    REJECT_MATCH = "reject_match"
    RUN_SYNC = "run_sync"
    CONTACT_CUSTOMER = "contact_customer"
    MANUAL_REVIEW = "manual_review"


class SuggestedAction(BaseModel):
    type: ActionType
    description: str = Field(min_length=1, max_length=300)
    match_id: uuid.UUID | None = None


class Explanation(BaseModel):
    summary: str = Field(min_length=1, max_length=800)
    likely_cause: Cause
    confidence: Literal["low", "medium", "high"]
    suggested_actions: list[SuggestedAction] = Field(default_factory=list, max_length=4)


class ExplainFacts(BaseModel):
    """Computed by our code, never by the model."""

    invoice_amount: Decimal
    currency: str
    confirmed_total: Decimal
    outstanding: Decimal
    overpaid_by: Decimal
    recon_status: ReconStatus
    paypal_status: str
    pending_suggestions: int
    unmatched_candidates: int
    refunded_total: Decimal = Decimal("0")


class ExplainOut(BaseModel):
    facts: ExplainFacts
    explanation: Explanation
    model: str
