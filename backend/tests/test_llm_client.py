import httpx
import pytest

from app.integrations.llm.base import LLMError
from app.integrations.llm.openai_compat import OpenAICompatClient


def _client(handler: httpx.MockTransport) -> OpenAICompatClient:
    return OpenAICompatClient(
        base_url="https://llm.test/v1", api_key="k", model="m", transport=handler
    )


async def test_returns_message_content() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/chat/completions")
        return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok": true}'}}]})

    client = _client(httpx.MockTransport(handler))
    assert await client.complete_json("sys", "user") == '{"ok": true}'
    await client.aclose()


async def test_non_200_raises_llm_error() -> None:
    client = _client(httpx.MockTransport(lambda request: httpx.Response(500)))
    with pytest.raises(LLMError):
        await client.complete_json("sys", "user")
    await client.aclose()


async def test_bad_shape_raises_llm_error() -> None:
    client = _client(httpx.MockTransport(lambda request: httpx.Response(200, json={"nope": 1})))
    with pytest.raises(LLMError):
        await client.complete_json("sys", "user")
    await client.aclose()
