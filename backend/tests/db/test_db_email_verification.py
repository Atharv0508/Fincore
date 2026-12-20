from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from app.core.exceptions import BadRequestError
from app.models import EmailToken
from app.services.email_verification import issue_token, verify_email


async def test_valid_link_verifies_the_user(seed, session) -> None:
    user = await seed.user()
    user.email_verified_at = None
    await session.commit()
    raw = await issue_token(session, user, "verify")
    verified = await verify_email(session, raw)
    assert verified.email_verified_at is not None


async def test_second_click_still_succeeds(seed, session) -> None:
    user = await seed.user()
    raw = await issue_token(session, user, "verify")
    await verify_email(session, raw)
    again = await verify_email(session, raw)
    assert again.email_verified_at is not None


async def test_expired_link_is_rejected(seed, session) -> None:
    user = await seed.user()
    user.email_verified_at = None
    await session.commit()
    raw = await issue_token(session, user, "verify")
    await session.execute(
        update(EmailToken).values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
    )
    await session.commit()
    session.expire_all()
    with pytest.raises(BadRequestError):
        await verify_email(session, raw)


async def test_unknown_token_is_rejected(seed, session) -> None:
    with pytest.raises(BadRequestError):
        await verify_email(session, "not-a-real-token-value")
