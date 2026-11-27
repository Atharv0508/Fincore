import uuid

from app.integrations.paypal.diagnostics import diagnose

CID = uuid.uuid4()
GOOD = {
    "id": "WH-1",
    "url": f"https://x.ngrok-free.dev/webhooks/paypal/{CID}",
    "event_types": [{"name": "*"}],
}
EVENT = {"id": "EV-1", "event_type": "INVOICING.INVOICE.PAID"}


def run(**overrides: object) -> list[str]:
    args: dict[str, object] = {
        "connection_id": CID,
        "stored_webhook_id": "WH-1",
        "webhooks": [GOOD],
        "events": [EVENT],
    }
    args.update(overrides)
    return diagnose(**args)  # type: ignore[arg-type]


def test_healthy_setup_has_no_problems() -> None:
    assert run() == []


def test_no_webhook_registered() -> None:
    [problem] = run(webhooks=[])
    assert "no webhook registered" in problem


def test_no_stored_webhook_id() -> None:
    [problem] = run(stored_webhook_id=None)
    assert "No webhook_id is stored" in problem


def test_stored_id_from_another_app() -> None:
    [problem] = run(stored_webhook_id="WH-OTHER")
    assert "does not belong" in problem


def test_url_pointing_at_another_connection() -> None:
    bad = {**GOOD, "url": f"https://x.ngrok-free.dev/webhooks/paypal/{uuid.uuid4()}"}
    [problem] = run(webhooks=[bad])
    assert "does not end with" in problem


def test_no_events_recorded() -> None:
    [problem] = run(events=[])
    assert "no webhook events" in problem
