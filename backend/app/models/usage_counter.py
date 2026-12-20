import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPkMixin


class UsageCounter(UUIDPkMixin, Base):
    """Fixed-window request counter, one row per user, kind and window."""

    __tablename__ = "usage_counters"
    __table_args__ = (UniqueConstraint("user_id", "kind", "window_start"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(32))  # e.g. "chat:3600"
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    count: Mapped[int] = mapped_column(default=0)
