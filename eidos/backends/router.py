from typing import Any

import openai

from eidos.backends.base import Backend
from eidos.config import load_settings

_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


class OpenRouterBackend(Backend):
    """Cloud inference via OpenRouter (OpenAI-compatible API)."""

    def __init__(self) -> None:
        settings = load_settings()
        settings.validate_router()
        self._model = settings.openrouter_model
        self._max_tokens = settings.openrouter_max_tokens
        self._client = openai.OpenAI(
            api_key=settings.openrouter_api_key,
            base_url=_OPENROUTER_BASE_URL,
        )

    @property
    def model_name(self) -> str:
        return self._model

    def generate(self, *, system: str, message: str) -> str:
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": message},
                ],
                temperature=0.4,
                max_tokens=self._max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"OpenRouter error: {e}") from e

    def generate_chat(self, *, system: str, messages: list[dict[str, Any]]) -> str:
        try:
            payload = [{"role": "system", "content": system}, *messages]
            response = self._client.chat.completions.create(
                model=self._model,
                messages=payload,  # type: ignore[arg-type]
                temperature=0.7,
                max_tokens=self._max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            raise RuntimeError(f"OpenRouter error: {e}") from e
