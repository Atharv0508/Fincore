import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, TimestampMixin, UUIDPkMixin
from app.models.enums import ProposalStatus, ProposalType, enum_col


class ProposedAction(UUIDPkMixin, ConnectionScopedMixin, TimestampMixin, Base):
    """An action the AI suggested. Nothing happens until a human approves it."""

    __tablename__ = "proposed_actions"

    action_type: Mapped[ProposalType] = mapped_column(enum_col(ProposalType))
    match_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("matches.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[ProposalStatus] = mapped_column(
        enum_col(ProposalStatus), default=ProposalStatus.PENDING, index=True
    )
    proposed_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
