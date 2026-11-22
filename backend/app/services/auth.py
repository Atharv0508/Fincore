from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, UnauthorizedError
from app.integrations.google import verify_google_credential
from app.models import User
from app.repositories import user as user_repo


async def login_with_google(session: AsyncSession, credential: str) -> User:
    identity = await verify_google_credential(credential)

    user = await user_repo.get_by_google_sub(session, identity.sub)
    if user is None:
        user = await user_repo.get_by_email(session, identity.email)
        if user is not None:
            if user.google_sub not in (None, identity.sub):
                raise UnauthorizedError("this email is linked to a different Google account")
            user.google_sub = identity.sub  # first Google login for a pre-existing account
        else:
            user = User(email=identity.email, name=identity.name, google_sub=identity.sub)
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
