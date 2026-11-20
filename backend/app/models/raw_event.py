from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ConnectionScopedMixin, UUIDPkMixin
from app.models.enums import EventSource, enum_col


class RawEvent(UUIDPkMixin, ConnectionScopedMixin, Base):
    __tablename__ = "raw_events"
    __table_args__ = (UniqueConstraint("connection_id", "source", "external_id"),)

    source: Mapped[EventSource] = mapped_column(enum_col(EventSource))
    event_type: Mapped[str] = mapped_column(String(100))
    external_id: Mapped[str] = mapped_column(String(100))  # PayPal event / transaction id
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    signature_verified: Mapped[bool] = mapped_column(default=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
