import uuid
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.exceptions import BadRequestError, NotFoundError, UnauthorizedError
from app.core.security import decode_access_token
from app.models import PayPalConnection, User
from app.models.enums import ConnectionStatus
from app.repositories import connection as connection_repo
from app.repositories import user as user_repo

bearer_scheme = HTTPBearer(auto_error=False)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    user_id = decode_access_token(creds.credentials) if creds else None
    user = await user_repo.get_by_id(session, user_id) if user_id else None
    if user is None or not user.is_active:
        raise UnauthorizedError("invalid or expired token")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_owned_connection(
    connection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> PayPalConnection:
    connection = await connection_repo.get_for_user(session, connection_id, user.id)
    if connection is None:
        # 404, not 403: don't reveal that someone else's connection exists.
        raise NotFoundError("connection not found")
    return connection


OwnedConnection = Annotated[PayPalConnection, Depends(get_owned_connection)]


async def get_active_connection(connection: OwnedConnection) -> PayPalConnection:
    if connection.status == ConnectionStatus.DISCONNECTED:
        raise BadRequestError("connection is disconnected")
    return connection


ActiveConnection = Annotated[PayPalConnection, Depends(get_active_connection)]
