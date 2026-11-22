import uuid
from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import JWT_ALGORITHM, create_access_token, decode_access_token
from app.main import app


def test_token_roundtrip() -> None:
    user_id = uuid.uuid4()
    assert decode_access_token(create_access_token(user_id)) == user_id


def test_garbage_token_rejected() -> None:
    assert decode_access_token("nope") is None


def test_expired_token_rejected() -> None:
    expired = jwt.encode(
        {"sub": str(uuid.uuid4()), "exp": datetime.now(UTC) - timedelta(minutes=1)},
        settings.jwt_secret,
        algorithm=JWT_ALGORITHM,
    )
    assert decode_access_token(expired) is None


def test_me_requires_valid_token() -> None:
    client = TestClient(app)
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer nope"}).status_code == 401
