from __future__ import annotations

from openai import AsyncOpenAI

from earn_agent.config.settings import ArkSettings
from earn_agent.utils.logging import get_logger
from earn_agent.utils.retry import llm_retry

_logger = get_logger(__name__)


class LLMClient:
    def __init__(self, settings: ArkSettings) -> None:
        self._client = AsyncOpenAI(
            api_key=settings.api_key,
            base_url=settings.base_url,
        )
        self._model = settings.model

    @llm_retry
    async def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4096,
    ) -> str:
        _logger.debug("llm_call_start", model=self._model)
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = response.choices[0].message.content or ""
        _logger.debug("llm_call_complete", tokens=response.usage.total_tokens if response.usage else 0)
        return content

    async def close(self) -> None:
        await self._client.close()
