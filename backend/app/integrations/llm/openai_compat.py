import httpx

from app.integrations.llm.base import LLMError


class OpenAICompatClient:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.model = model
        self._http = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            transport=transport,
            headers={"Authorization": f"Bearer {api_key}"},
        )

    async def complete_json(self, system: str, user: str) -> str:
        try:
            resp = await self._http.post(
                "/chat/completions",
                json={
                    "model": self.model,
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                },
            )
        except httpx.HTTPError as exc:
            raise LLMError("could not reach the LLM provider") from exc
        if resp.status_code != 200:
            raise LLMError(f"LLM provider returned {resp.status_code}")
        try:
            content = resp.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("unexpected LLM response shape") from exc
        if not isinstance(content, str):
            raise LLMError("unexpected LLM response shape")
        return content

    async def aclose(self) -> None:
        await self._http.aclose()
