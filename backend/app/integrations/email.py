import base64
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import httpx

from app.core import metrics
from app.core.config import settings
from app.core.exceptions import UpstreamError

logger = logging.getLogger(__name__)
RESEND_URL = "https://api.resend.com/emails"


@dataclass(frozen=True)
class Attachment:
    filename: str
    content: bytes


async def send_email(
    *,
    to: str,
    subject: str,
    text: str,
    html: str,
    attachments: Sequence[Attachment] = (),
) -> None:
    if not settings.resend_api_key:
        # Local development: no provider configured. Log the email and save attachments.
        logger.warning(
            "EMAIL (not sent, no RESEND_API_KEY) to=%s subject=%s\n%s", to, subject, text
        )
        if attachments:
            outbox = Path(".email_outbox")
            outbox.mkdir(exist_ok=True)
            for a in attachments:
                (outbox / a.filename).write_bytes(a.content)
            logger.warning("Attachments saved to %s", outbox.resolve())
        return

    payload: dict[str, object] = {
        "from": settings.email_from,
        "to": [to],
        "subject": subject,
        "text": text,
        "html": html,
    }
    if attachments:
        payload["attachments"] = [
            {"filename": a.filename, "content": base64.b64encode(a.content).decode()}
            for a in attachments
        ]
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(
                RESEND_URL,
                json=payload,
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            )
    except httpx.HTTPError as exc:
        metrics.EMAILS.add(1, {"outcome": "failed"})
        raise UpstreamError("could not reach the email service") from exc
    if response.status_code >= 400:
        logger.error("Resend rejected an email: %s %s", response.status_code, response.text[:300])
        metrics.EMAILS.add(1, {"outcome": "failed"})
        raise UpstreamError("the email service rejected the message")
    metrics.EMAILS.add(1, {"outcome": "sent"})
