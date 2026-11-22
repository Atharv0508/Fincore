from collections.abc import Sequence

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, OwnedConnection, SessionDep
from app.models import PayPalConnection
from app.repositories import connection as connection_repo
from app.schemas.connection import ConnectionCreate, ConnectionOut, ConnectionUpdate
from app.services import connection as connection_service

router = APIRouter(prefix="/connections", tags=["connections"])


@router.post("", response_model=ConnectionOut, status_code=status.HTTP_201_CREATED)
async def create_connection(
    body: ConnectionCreate, user: CurrentUser, session: SessionDep
) -> PayPalConnection:
    return await connection_service.create_connection(session, user, body)


@router.get("", response_model=list[ConnectionOut])
async def list_connections(user: CurrentUser, session: SessionDep) -> Sequence[PayPalConnection]:
    return await connection_repo.list_for_user(session, user.id)


@router.get("/{connection_id}", response_model=ConnectionOut)
async def get_connection(connection: OwnedConnection) -> PayPalConnection:
    return connection


@router.patch("/{connection_id}", response_model=ConnectionOut)
async def update_connection(
    body: ConnectionUpdate, connection: OwnedConnection, session: SessionDep
) -> PayPalConnection:
    return await connection_service.update_connection(session, connection, body)


@router.delete("/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_connection(connection: OwnedConnection, session: SessionDep) -> None:
    await connection_service.disconnect(session, connection)
