import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, UpstreamError
from app.core.security import encrypt_secret
from app.integrations.paypal.client import PayPalAPIError, PayPalClient
from app.models import PayPalConnection, User
from app.models.enums import ConnectionStatus
from app.schemas.connection import ConnectionCreate, ConnectionUpdate


async def create_connection(
    session: AsyncSession, user: User, data: ConnectionCreate
) -> PayPalConnection:
    try:
        async with PayPalClient(data.client_id, data.client_secret, data.environment) as client:
            await client.check_credentials()
    except PayPalAPIError as exc:
        raise BadRequestError("PayPal rejected these credentials") from exc
    except httpx.HTTPError as exc:
        raise UpstreamError("could not reach PayPal") from exc

    connection = PayPalConnection(
        user_id=user.id,
        label=data.label,
        environment=data.environment,
        client_id=data.client_id,
        client_secret_encrypted=encrypt_secret(data.client_secret),
        webhook_id=data.webhook_id or None,
    )
    session.add(connection)
    await session.commit()
    await session.refresh(connection)
    return connection


async def update_connection(
    session: AsyncSession, connection: PayPalConnection, data: ConnectionUpdate
) -> PayPalConnection:
    if data.label is not None:
        connection.label = data.label
    if "webhook_id" in data.model_fields_set:
        connection.webhook_id = data.webhook_id or None
    await session.commit()
    await session.refresh(connection)
    return connection


async def disconnect(session: AsyncSession, connection: PayPalConnection) -> None:
    """Soft delete: keeps the financial history; webhooks for it are rejected from now on."""
    connection.status = ConnectionStatus.DISCONNECTED
    await session.commit()
