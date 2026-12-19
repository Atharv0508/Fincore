# Checks the LLM settings exactly as the app sees them. Prints no secrets.
# Run it in AWS:  .\run-task.ps1 python -m scripts.llm_check
import asyncio

import httpx

from app.core.config import settings


async def main() -> None:
    key = settings.llm_api_key
    print(f"base_url={settings.llm_base_url} model={settings.llm_model}")
    print(
        f"key: length={len(key)} starts_with_gsk={key.startswith('gsk_')} "
        f"has_whitespace={any(c.isspace() for c in key)}"
    )
    headers = {"Authorization": f"Bearer {key}"}
    async with httpx.AsyncClient(base_url=settings.llm_base_url, timeout=30) as client:
        models = await client.get("/models", headers=headers)
        print(f"GET /models -> {models.status_code}")
        chat = await client.post(
            "/chat/completions",
            headers=headers,
            json={
                "model": settings.llm_model,
                "messages": [{"role": "user", "content": "Say ok"}],
                "max_tokens": 5,
            },
        )
        print(f"POST /chat/completions -> {chat.status_code}")
        if chat.status_code != 200:
            try:
                error = chat.json().get("error", {})
            except ValueError:
                error = {}
            print(f"error code={error.get('code')} type={error.get('type')}")


if __name__ == "__main__":
    asyncio.run(main())
