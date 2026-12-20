import pytest

from app.core.exceptions import RateLimitError
from app.services.rate_limit import enforce


async def test_chat_is_blocked_after_the_hourly_cap(seed, session) -> None:
    user = await seed.user()
    for _ in range(30):
        await enforce(session, user, "chat")
    with pytest.raises(RateLimitError):
        await enforce(session, user, "chat")


async def test_demo_users_have_a_lower_cap(seed, session) -> None:
    user = await seed.user()
    user.is_demo = True
    for _ in range(20):
        await enforce(session, user, "chat")
    with pytest.raises(RateLimitError):
        await enforce(session, user, "chat")


async def test_limits_are_per_user(seed, session) -> None:
    first = await seed.user()
    for _ in range(30):
        await enforce(session, first, "chat")
    second = await seed.user(email="other@example.com")
    await enforce(session, second, "chat")  # does not raise
