import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, Money, TimestampMixin, UUIDPkMixin


class Payment(UUIDPkMixin, ConnectionScopedMixin, TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (UniqueConstraint("connection_id", "external_id"),)

    external_id: Mapped[str] = mapped_column(String(100))  # PayPal transaction id
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("invoices.id", ondelete="SET NULL"), index=True
    )
    settlement_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("settlements.id", ondelete="SET NULL"), index=True
    )
    gross_amount: Mapped[Decimal] = mapped_column(Money)
    fee_amount: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"))
    net_amount: Mapped[Decimal] = mapped_column(Money)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(32))
    payer_email: Mapped[str | None] = mapped_column(String(320))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
