from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.core.security import create_access_token
from app.models import User
from app.schemas.auth import (
    GoogleLoginRequest,
    LoginRequest,
    RegisterRequest,
    TokenOut,
    UserOut,
    VerifyEmailRequest,
)
from app.services import auth as auth_service
from app.services import email_verification, rate_limit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/google", response_model=TokenOut)
async def google_login(body: GoogleLoginRequest, session: SessionDep) -> TokenOut:
    user = await auth_service.login_with_google(session, body.credential)
    return TokenOut(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> User:
    return user


@router.post("/register", response_model=TokenOut, status_code=201)
async def register(body: RegisterRequest, session: SessionDep) -> TokenOut:
    user = await auth_service.register_with_password(
        session, body.email, body.password, body.name.strip()
    )
    return TokenOut(access_token=create_access_token(user.id))


@router.post("/login", response_model=TokenOut)
async def password_login(body: LoginRequest, session: SessionDep) -> TokenOut:
    user = await auth_service.login_with_password(session, body.email, body.password)
    return TokenOut(access_token=create_access_token(user.id))


@router.post("/demo", response_model=TokenOut)
async def demo_login(session: SessionDep) -> TokenOut:
    user = await auth_service.login_demo(session)
    return TokenOut(access_token=create_access_token(user.id))


@router.post("/verify-email", status_code=204)
async def verify_email(body: VerifyEmailRequest, session: SessionDep) -> None:
    await email_verification.verify_email(session, body.token)


@router.post("/resend-verification", status_code=204)
async def resend_verification(user: CurrentUser, session: SessionDep) -> None:
    if user.email_verified_at is not None:
        return
    await rate_limit.enforce(session, user, "email")
    await email_verification.send_verification_email(session, user)
