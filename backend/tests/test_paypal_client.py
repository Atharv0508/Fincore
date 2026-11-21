import httpx
import pytest

from app.integrations.paypal.client import PayPalClient
from app.models.enums import Environment

HEADERS = {
    "paypal-auth-algo": "SHA256withRSA",
    "paypal-cert-url": "https://example.com/cert",
    "paypal-transmission-id": "1",
    "paypal-transmission-sig": "sig",
    "paypal-transmission-time": "2026-01-01T00:00:00Z",
}


def _transport(status: str) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/oauth2/token":
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        return httpx.Response(200, json={"verification_status": status})

    return httpx.MockTransport(handler)


@pytest.mark.parametrize(("status", "expected"), [("SUCCESS", True), ("FAILURE", False)])
async def test_verify_webhook(status: str, expected: bool) -> None:
    async with PayPalClient("id", "secret", Environment.SANDBOX, transport=_transport(status)) as c:
        assert await c.verify_webhook(HEADERS, "WH-1", {"id": "EV-1"}) is expected


async def test_missing_headers_fail_verification() -> None:
    async with PayPalClient(
        "id", "secret", Environment.SANDBOX, transport=_transport("SUCCESS")
    ) as c:
        assert await c.verify_webhook({}, "WH-1", {}) is False
