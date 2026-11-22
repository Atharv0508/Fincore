from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import GoogleLoginRequest, TokenOut, UserOut
from app.services import auth as auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/google", response_model=TokenOut)
async def google_login(body: GoogleLoginRequest, session: SessionDep) -> TokenOut:
    user = await auth_service.login_with_google(session, body.credential)
    return TokenOut(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> User:
    return user
