import time
from collections.abc import AsyncIterator, Mapping
from datetime import datetime, timedelta
from types import TracebackType
from typing import Any, Self

import httpx

from app.models.enums import Environment

BASE_URLS = {
    Environment.SANDBOX: "https://api-m.sandbox.paypal.com",
    Environment.LIVE: "https://api-m.paypal.com",
}


class PayPalAPIError(Exception):
    pass


class PayPalClient:
    def __init__(
        self,
        client_id: str,
        client_secret: str,
        environment: Environment,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._http = httpx.AsyncClient(
            base_url=BASE_URLS[environment], timeout=15.0, transport=transport
        )
        self._token: str | None = None
        self._token_expires_at = 0.0

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self._http.aclose()

    async def _get_token(self) -> str:
        if self._token and time.monotonic() < self._token_expires_at:
            return self._token
        resp = await self._http.post(
            "/v1/oauth2/token",
            auth=(self._client_id, self._client_secret),
            data={"grant_type": "client_credentials"},
        )
        if resp.status_code != 200:
            raise PayPalAPIError(f"token request failed: {resp.status_code}")
        data = resp.json()
        token: str = data["access_token"]
        self._token = token
        self._token_expires_at = time.monotonic() + int(data["expires_in"]) - 60
        return token

    async def check_credentials(self) -> None:
        """Raises PayPalAPIError if PayPal rejects the client id/secret."""
        await self._get_token()

    async def verify_webhook(
        self, headers: Mapping[str, str], webhook_id: str, event: dict[str, Any]
    ) -> bool:
        try:
            body = {
                "auth_algo": headers["paypal-auth-algo"],
                "cert_url": headers["paypal-cert-url"],
                "transmission_id": headers["paypal-transmission-id"],
                "transmission_sig": headers["paypal-transmission-sig"],
                "transmission_time": headers["paypal-transmission-time"],
                "webhook_id": webhook_id,
                "webhook_event": event,
            }
        except KeyError:
            return False
        token = await self._get_token()
        resp = await self._http.post(
            "/v1/notifications/verify-webhook-signature",
            json=body,
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code != 200:
            raise PayPalAPIError(f"verify request failed: {resp.status_code}")
        return bool(resp.json().get("verification_status") == "SUCCESS")

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        token = await self._get_token()
        resp = await self._http.get(
            path, params=params, headers={"Authorization": f"Bearer {token}"}
        )
        if resp.status_code != 200:
            raise PayPalAPIError(f"GET {path} failed: {resp.status_code} {resp.text[:300]}")
        data: dict[str, Any] = resp.json()
        return data

    async def list_invoices(self) -> AsyncIterator[dict[str, Any]]:
        page = 1
        while True:
            data = await self._get(
                "/v2/invoicing/invoices",
                {"page": page, "page_size": 100, "total_required": "true"},
            )
            for item in data.get("items", []):
                yield item
            if page >= int(data.get("total_pages", 1)):
                return
            page += 1

    async def search_transactions(
        self, start: datetime, end: datetime
    ) -> AsyncIterator[dict[str, Any]]:
        # Transaction Search allows at most 31 days per request, so we use 30-day windows.
        fmt = "%Y-%m-%dT%H:%M:%S+0000"
        window_start = start
        while window_start < end:
            window_end = min(window_start + timedelta(days=30), end)
            page = 1
            while True:
                data = await self._get(
                    "/v1/reporting/transactions",
                    {
                        "start_date": window_start.strftime(fmt),
                        "end_date": window_end.strftime(fmt),
                        "fields": "all",
                        "page_size": 100,
                        "page": page,
                    },
                )
                for detail in data.get("transaction_details", []):
                    yield detail
                if page >= int(data.get("total_pages", 1)):
                    break
                page += 1
            window_start = window_end

    async def list_webhooks(self) -> list[dict[str, Any]]:
        data = await self._get("/v1/notifications/webhooks", {})
        return list(data.get("webhooks", []))

    async def list_webhook_events(self, *, page_size: int = 20) -> list[dict[str, Any]]:
        data = await self._get("/v1/notifications/webhooks-events", {"page_size": page_size})
        return list(data.get("events", []))

    async def resend_webhook_event(self, event_id: str, webhook_id: str) -> None:
        token = await self._get_token()
        resp = await self._http.post(
            f"/v1/notifications/webhooks-events/{event_id}/resend",
            json={"webhook_ids": [webhook_id]},
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code not in (200, 202):
            raise PayPalAPIError(f"resend failed: {resp.status_code} {resp.text[:300]}")
