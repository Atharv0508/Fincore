from fastapi import APIRouter

from app.api.deps import CurrentUser, OwnedConnection, SessionDep
from app.schemas.export import ExportOut, ExportRequest
from app.services import export as export_service
from app.services import rate_limit

router = APIRouter(prefix="/connections/{connection_id}", tags=["exports"])


@router.post("/export", response_model=ExportOut)
async def export_report(
    body: ExportRequest, connection: OwnedConnection, user: CurrentUser, session: SessionDep
) -> ExportOut:
    await rate_limit.enforce(session, user, "export")
    await export_service.send_report(session, user, connection, body.kind, body.format)
    return ExportOut(sent_to=user.email)
