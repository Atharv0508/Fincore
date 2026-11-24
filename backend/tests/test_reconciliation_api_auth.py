import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

MID = uuid.uuid4()


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/summary"),
        ("GET", "/invoices"),
        ("GET", "/payments"),
        ("GET", "/matches"),
        ("GET", "/audit-log"),
        ("POST", f"/matches/{MID}/confirm"),
        ("POST", f"/matches/{MID}/reject"),
        ("POST", "/sync"),
        ("POST", "/reconcile"),
        ("POST", f"/invoices/{MID}/explain"),
        ("POST", "/chat"),
        ("GET", "/proposals"),
        ("POST", f"/proposals/{MID}/approve"),
        ("POST", f"/proposals/{MID}/reject"),
    ],
)
def test_endpoints_require_auth(method: str, path: str) -> None:
    response = TestClient(app).request(
        method,
        f"/connections/{uuid.uuid4()}{path}",
        json={"messages": [{"role": "user", "content": "hi"}]},
    )
    assert response.status_code == 401
