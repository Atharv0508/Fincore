import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from google.auth.exceptions import TransportError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.core.config import settings
from app.core.exceptions import UnauthorizedError, UpstreamError


@dataclass(frozen=True)
class GoogleIdentity:
    sub: str
    email: str
    name: str | None


def _verify(token: str) -> Mapping[str, Any]:
    # Checks signature, expiry, issuer and that the token was issued for OUR client id.
    return dict(
        id_token.verify_oauth2_token(
            token,
            google_requests.Request(),
            settings.google_client_id,
            clock_skew_in_seconds=10,
        )
    )


async def verify_google_credential(token: str) -> GoogleIdentity:
    try:
        claims = await asyncio.to_thread(_verify, token)  # blocking network call
    except ValueError as exc:
        raise UnauthorizedError("invalid Google credential") from exc
    except TransportError as exc:
        raise UpstreamError("could not reach Google") from exc
    if not claims.get("email") or not claims.get("email_verified"):
        raise UnauthorizedError("Google account email is not verified")
    return GoogleIdentity(
        sub=str(claims["sub"]),
        email=str(claims["email"]).lower(),
        name=claims.get("name"),
    )
