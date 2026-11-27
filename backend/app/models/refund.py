import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, Money, TimestampMixin, UUIDPkMixin
from app.models.enums import RefundKind, enum_col


class Refund(UUIDPkMixin, ConnectionScopedMixin, TimestampMixin, Base):
    """Money returned to a buyer: refunds, chargebacks and reversals."""

    __tablename__ = "refunds"
    __table_args__ = (UniqueConstraint("connection_id", "external_id"),)

    external_id: Mapped[str] = mapped_column(String(100))
    original_external_id: Mapped[str | None] = mapped_column(String(100), index=True)
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("payments.id", ondelete="SET NULL"), index=True
    )
    kind: Mapped[RefundKind] = mapped_column(enum_col(RefundKind))
    amount: Mapped[Decimal] = mapped_column(Money)  # positive: money returned to the buyer
    # positive = fees PayPal returned, negative = extra fees charged (e.g. chargeback fee)
    fee_adjustment: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(32))
    occurred_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
