import httpx
import pytest

from app.integrations.llm.base import LLMError
from app.integrations.llm.openai_compat import OpenAICompatClient

OK = {"choices": [{"message": {"content": '{"ok": true}'}}]}


async def _no_sleep(seconds: float) -> None:
    return None


def _client(
    transport: httpx.MockTransport,
    *,
    max_retries: int = 3,
    sleep=_no_sleep,  # type: ignore[no-untyped-def]
) -> OpenAICompatClient:
    return OpenAICompatClient(
        base_url="https://llm.test/v1",
        api_key="k",
        model="m",
        transport=transport,
        max_retries=max_retries,
        sleep=sleep,
    )


async def test_returns_message_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(200, json=OK)

    client = _client(httpx.MockTransport(handler))
    assert await client.complete_json("sys", "user") == '{"ok": true}'
    await client.aclose()


async def test_non_retryable_status_raises_immediately() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(401)

    client = _client(httpx.MockTransport(handler))
    with pytest.raises(LLMError):
        await client.complete_json("sys", "user")
    assert attempts == 1
    await client.aclose()


async def test_bad_shape_raises_llm_error() -> None:
    client = _client(httpx.MockTransport(lambda request: httpx.Response(200, json={"nope": 1})))
    with pytest.raises(LLMError):
        await client.complete_json("sys", "user")
    await client.aclose()


async def test_retries_429_then_succeeds() -> None:
    attempts = 0
    delays: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return httpx.Response(429, headers={"retry-after": "1"})
        return httpx.Response(200, json=OK)

    async def fake_sleep(seconds: float) -> None:
        delays.append(seconds)

    client = _client(httpx.MockTransport(handler), sleep=fake_sleep)
    assert await client.complete_json("sys", "user") == '{"ok": true}'
    assert attempts == 3
    assert delays == [1.0, 1.0]
    await client.aclose()


async def test_gives_up_after_max_retries() -> None:
    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(429)

    client = _client(httpx.MockTransport(handler), max_retries=2)
    with pytest.raises(LLMError, match="429"):
        await client.complete_json("sys", "user")
    assert attempts == 3
    await client.aclose()
