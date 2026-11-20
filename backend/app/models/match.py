import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, TimestampMixin, UUIDPkMixin
from app.models.enums import MatchStatus, MatchType, enum_col


class Match(UUIDPkMixin, ConnectionScopedMixin, TimestampMixin, Base):
    __tablename__ = "matches"
    __table_args__ = (
        UniqueConstraint("invoice_id", "payment_id"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    )

    invoice_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("invoices.id", ondelete="CASCADE"), index=True
    )
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("payments.id", ondelete="CASCADE"), index=True
    )
    match_type: Mapped[MatchType] = mapped_column(enum_col(MatchType))
    status: Mapped[MatchStatus] = mapped_column(
        enum_col(MatchStatus), default=MatchStatus.SUGGESTED, index=True
    )
    confidence: Mapped[Decimal] = mapped_column(Numeric(4, 3))
    reason: Mapped[str | None] = mapped_column(Text)
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
