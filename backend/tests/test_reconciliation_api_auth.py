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
    ],
)
def test_endpoints_require_auth(method: str, path: str) -> None:
    response = TestClient(app).request(method, f"/connections/{uuid.uuid4()}{path}")
    assert response.status_code == 401
