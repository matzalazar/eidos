from typing import Any

import ollama

from eidos.backends.base import Backend
from eidos.config import load_settings


class OllamaBackend(Backend):
    """Local inference via Ollama."""

    def __init__(self) -> None:
        settings = load_settings()
        self._model = settings.ollama_model
        self._client = ollama.Client(host=settings.ollama_base_url)

    @property
    def model_name(self) -> str:
        return self._model

    def generate(self, *, system: str, message: str) -> str:
        try:
            response = self._client.chat(
                model=self._model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": message},
                ],
                options={"temperature": 0.4, "top_p": 0.9},
            )
            return response.message.content or ""
        except Exception as e:
            raise RuntimeError(f"Ollama error: {e}") from e

    def generate_chat(self, *, system: str, messages: list[dict[str, Any]]) -> str:
        try:
            full_messages = [{"role": "system", "content": system}] + messages
            response = self._client.chat(
                model=self._model,
                messages=full_messages,
                options={"temperature": 0.7, "top_p": 0.9},
            )
            return response.message.content or ""
        except Exception as e:
            raise RuntimeError(f"Ollama error: {e}") from e
