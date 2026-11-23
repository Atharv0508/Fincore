from collections.abc import AsyncIterator

from app.core.config import settings
from app.core.exceptions import NotConfiguredError
from app.integrations.llm.base import LLMClient, LLMError
from app.integrations.llm.openai_compat import OpenAICompatClient

__all__ = ["LLMClient", "LLMError", "get_llm_client"]


async def get_llm_client() -> AsyncIterator[LLMClient]:
    if not settings.llm_api_key or not settings.llm_model:
        raise NotConfiguredError("AI is not configured (set LLM_API_KEY and LLM_MODEL)")
    client = OpenAICompatClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout=settings.llm_timeout_seconds,
    )
    try:
        yield client
    finally:
        await client.aclose()
