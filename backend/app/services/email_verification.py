import hashlib
import logging
import secrets
from datetime import UTC, datetime, timedelta
from html import escape

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestError
from app.integrations.email import send_email
from app.models import EmailToken, User
from app.repositories import user as user_repo

logger = logging.getLogger(__name__)
TOKEN_TTL = timedelta(hours=24)


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


async def issue_token(session: AsyncSession, user: User, purpose: str) -> str:
    raw = secrets.token_urlsafe(32)
    session.add(
        EmailToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=_hash(raw),
            expires_at=datetime.now(UTC) + TOKEN_TTL,
        )
    )
    await session.commit()
    return raw


async def send_verification_email(session: AsyncSession, user: User) -> None:
    raw = await issue_token(session, user, "verify")
    link = f"{settings.app_base_url}/verify-email?token={raw}"
    name = escape(user.name or "there")
    await send_email(
        to=user.email,
        subject="Verify your FinCore email",
        text=f"Hi {user.name or 'there'},\n\nConfirm your email to start using FinCore:\n{link}\n\n"
        "The link works for 24 hours. If you didn't sign up, ignore this email.",
        html=f"<p>Hi {name},</p><p>Confirm your email to start using FinCore:</p>"
        f'<p><a href="{link}" style="background:#2340B5;color:#fff;padding:10px 18px;'
        'border-radius:4px;text-decoration:none;font-weight:600">Verify email</a></p>'
        '<p style="color:#4B5F59">The link works for 24 hours. '
        "If you didn't sign up, ignore this email.</p>",
    )


async def verify_email(session: AsyncSession, raw: str) -> User:
    row = (
        await session.execute(
            select(EmailToken).where(
                EmailToken.token_hash == _hash(raw), EmailToken.purpose == "verify"
            )
        )
    ).scalar_one_or_none()
    user = await user_repo.get_by_id(session, row.user_id) if row else None
    if row is None or user is None:
        raise BadRequestError("This verification link is invalid.")

    if row.used_at is None:  # a second click on a used link still counts as success
        now = datetime.now(UTC)
        if row.expires_at < now:
            raise BadRequestError("This link has expired. Request a new one.")
        row.used_at = now
        if user.email_verified_at is None:
            user.email_verified_at = now
        await session.commit()
    return user
