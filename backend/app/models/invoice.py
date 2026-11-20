from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, Money, TimestampMixin, UUIDPkMixin
from app.models.enums import ReconStatus, enum_col


class Invoice(UUIDPkMixin, ConnectionScopedMixin, TimestampMixin, Base):
    __tablename__ = "invoices"
    __table_args__ = (UniqueConstraint("connection_id", "external_id"),)

    external_id: Mapped[str] = mapped_column(String(100))
    invoice_number: Mapped[str | None] = mapped_column(String(100), index=True)
    customer_name: Mapped[str | None] = mapped_column(String(255))
    customer_email: Mapped[str | None] = mapped_column(String(320))
    amount: Mapped[Decimal] = mapped_column(Money)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(32))  # PayPal's status, stored as-is
    recon_status: Mapped[ReconStatus] = mapped_column(
        enum_col(ReconStatus), default=ReconStatus.UNPAID, index=True
    )
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
