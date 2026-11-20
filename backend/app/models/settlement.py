from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, Money, TimestampMixin, UUIDPkMixin


class Settlement(UUIDPkMixin, ConnectionScopedMixin, TimestampMixin, Base):
    """A payout / transfer of funds out of the PayPal balance."""

    __tablename__ = "settlements"
    __table_args__ = (UniqueConstraint("connection_id", "external_id"),)

    external_id: Mapped[str] = mapped_column(String(100))
    amount: Mapped[Decimal] = mapped_column(Money)
    currency: Mapped[str] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(String(32))
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
