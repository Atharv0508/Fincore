import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ConnectionStatus, Environment


class ConnectionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    label: str = Field(min_length=1, max_length=100)
    environment: Environment = Environment.SANDBOX
    client_id: str = Field(min_length=1, max_length=255)
    client_secret: str = Field(min_length=1)
    webhook_id: str | None = Field(default=None, max_length=100)


class ConnectionUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    label: str | None = Field(default=None, min_length=1, max_length=100)
    webhook_id: str | None = Field(default=None, max_length=100)


class ConnectionOut(BaseModel):
    """Never includes the client secret."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    label: str
    environment: Environment
    status: ConnectionStatus
    client_id: str
    webhook_id: str | None
    last_synced_at: datetime | None
    created_at: datetime
