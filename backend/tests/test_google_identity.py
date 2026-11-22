from typing import Any

import pytest

from app.core.exceptions import UnauthorizedError
from app.integrations import google


async def test_verified_identity(monkeypatch: pytest.MonkeyPatch) -> None:
    claims = {"sub": "123", "email": "A@Example.com", "email_verified": True, "name": "A"}
    monkeypatch.setattr(google, "_verify", lambda token: claims)
    identity = await google.verify_google_credential("tok")
    assert identity.email == "a@example.com"
    assert identity.sub == "123"


async def test_unverified_email_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    claims = {"sub": "123", "email": "a@example.com", "email_verified": False}
    monkeypatch.setattr(google, "_verify", lambda token: claims)
    with pytest.raises(UnauthorizedError):
        await google.verify_google_credential("tok")


async def test_invalid_token_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(token: str) -> dict[str, Any]:
        raise ValueError("bad token")

    monkeypatch.setattr(google, "_verify", boom)
    with pytest.raises(UnauthorizedError):
        await google.verify_google_credential("tok")
