import asyncio
import logging
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError, UpstreamError
from app.core.security import DUMMY_HASH, hash_password, verify_password
from app.integrations.google import verify_google_credential
from app.models import User
from app.repositories import user as user_repo
from app.services.email_verification import send_verification_email

logger = logging.getLogger(__name__)


async def login_with_google(session: AsyncSession, credential: str) -> User:
    identity = await verify_google_credential(credential)

    user = await user_repo.get_by_google_sub(session, identity.sub)
    if user is None:
        user = await user_repo.get_by_email(session, identity.email)
        if user is not None:
            if user.google_sub not in (None, identity.sub):
                raise UnauthorizedError("this email is linked to a different Google account")
            user.google_sub = identity.sub  # first Google login for a pre-existing account
            user.password_hash = None  # Google has just proven ownership of this email
            user.email_verified_at = user.email_verified_at or datetime.now(UTC)
        else:
            user = User(
                email=identity.email,
                name=identity.name,
                google_sub=identity.sub,
                email_verified_at=datetime.now(UTC),
            )
            session.add(user)
        try:
            await session.commit()
        except IntegrityError:  # two first-logins raced; the unique constraint decided
            await session.rollback()
            user = await user_repo.get_by_google_sub(session, identity.sub)
            if user is None:
                raise ConflictError("could not create account") from None

    if not user.is_active:
        raise UnauthorizedError("account is disabled")
    return user


async def register_with_password(
    session: AsyncSession, email: str, password: str, name: str
) -> User:
    email = email.lower()
    existing = await user_repo.get_by_email(session, email)
    if existing is not None:
        if existing.password_hash is None:
            raise ConflictError("This email uses Google sign-in. Use “Continue with Google”.")
        raise ConflictError("An account with this email already exists. Sign in instead.")

    password_hash = await asyncio.to_thread(hash_password, password)  # CPU-heavy by design
    user = User(email=email, name=name, password_hash=password_hash)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:  # two sign-ups with the same email raced
        await session.rollback()
        raise ConflictError("An account with this email already exists. Sign in instead.") from None
    try:
        await send_verification_email(session, user)
    except UpstreamError:
        logger.exception("could not send the verification email for %s", user.id)
    return user


async def login_with_password(session: AsyncSession, email: str, password: str) -> User:
    user = await user_repo.get_by_email(session, email.lower())
    stored = user.password_hash if user and user.password_hash else DUMMY_HASH
    valid = await asyncio.to_thread(verify_password, password, stored)
    if user is None or user.password_hash is None or not valid:
        metrics.AUTH_EVENTS.add(1, {"method": "password", "outcome": "failed"})
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise UnauthorizedError("account is disabled")
    metrics.AUTH_EVENTS.add(1, {"method": "password", "outcome": "ok"})
    return user


DEMO_EMAIL = "demo@fincore.live"


async def login_demo(session: AsyncSession) -> User:
    user = await user_repo.get_by_email(session, DEMO_EMAIL)
    if user is None or not user.is_demo or not user.is_active:
        raise NotFoundError("The demo is not available right now")
    return user
