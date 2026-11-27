import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.exceptions import BadRequestError
from app.services.refresh import refresh_after_webhook, should_refresh
from app.services.webhook import ingest_paypal_webhook

router = APIRouter(prefix="/webhooks", tags=["webhooks"])
SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.post("/paypal/{connection_id}")
async def paypal_webhook(
    connection_id: uuid.UUID,
    request: Request,
    session: SessionDep,
    background: BackgroundTasks,
) -> dict[str, str]:
    try:
        event = await request.json()
    except ValueError:
        raise BadRequestError("invalid JSON") from None
    if not isinstance(event, dict):
        raise BadRequestError("expected a JSON object")

    result = await ingest_paypal_webhook(session, connection_id, request.headers, event)
    if result.is_new and should_refresh(result.event_type):
        background.add_task(refresh_after_webhook, connection_id)
    return {"status": "received" if result.is_new else "duplicate"}
