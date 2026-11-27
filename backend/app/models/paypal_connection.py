import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPkMixin
from app.models.enums import ConnectionStatus, Environment, enum_col


class PayPalConnection(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "paypal_connections"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    label: Mapped[str] = mapped_column(String(100))
    environment: Mapped[Environment] = mapped_column(
        enum_col(Environment), default=Environment.SANDBOX
    )
    client_id: Mapped[str] = mapped_column(String(255))
    client_secret_encrypted: Mapped[str] = mapped_column(Text)  # encrypt before saving (Fernet)
    webhook_id: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[ConnectionStatus] = mapped_column(
        enum_col(ConnectionStatus), default=ConnectionStatus.ACTIVE
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refresh_lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
