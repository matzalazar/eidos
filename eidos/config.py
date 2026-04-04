"""
Configuration loaded from environment variables (or a .env file).

Using pydantic-settings so every field is validated at startup —
a missing or malformed value fails fast rather than crashing mid-run.
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SUPPORTED_LANGS: tuple[str, ...] = ("es", "en")
SUPPORTED_MODES: tuple[str, ...] = ("local", "cloud")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # ── LLM backend ───────────────────────────────────────────────────────────
    default_mode: str = "local"
    default_lang: str = "en"

    ollama_model: str = "llama3"
    ollama_base_url: str = "http://localhost:11434"

    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_max_tokens: int = 2048

    # ── Paths ─────────────────────────────────────────────────────────────────
    source_path: Path = Path("input_pdfs")
    target_path: Path = Path("output_summaries")

    @field_validator("default_lang", mode="before")
    @classmethod
    def lang_supported(cls, v: object) -> str:
        normalized = str(v).strip().lower()
        if normalized not in SUPPORTED_LANGS:
            raise ValueError(f"DEFAULT_LANG must be one of {list(SUPPORTED_LANGS)}, got: {v!r}")
        return normalized

    @field_validator("default_mode", mode="before")
    @classmethod
    def mode_supported(cls, v: object) -> str:
        normalized = str(v).strip().lower()
        if normalized not in SUPPORTED_MODES:
            raise ValueError(f"DEFAULT_MODE must be one of {list(SUPPORTED_MODES)}, got: {v!r}")
        return normalized

    @field_validator("openrouter_max_tokens", mode="before")
    @classmethod
    def openrouter_max_tokens_supported(cls, v: object) -> int:
        try:
            tokens = v if isinstance(v, int) else int(str(v).strip())
        except (TypeError, ValueError):
            raise ValueError(f"OPENROUTER_MAX_TOKENS must be an integer, got: {v!r}") from None
        if tokens < 1:
            raise ValueError(f"OPENROUTER_MAX_TOKENS must be >= 1, got: {tokens}")
        return tokens

    def resolve_lang(self, value: str | None = None) -> str:
        """Return a supported language code, falling back to the configured default."""
        candidate = (value or self.default_lang or "").strip().lower()
        return candidate if candidate in SUPPORTED_LANGS else "en"

    def validate_router(self) -> None:
        """Raise ValueError if OpenRouter credentials are missing."""
        if not self.openrouter_api_key:
            raise ValueError("OPENROUTER_API_KEY is not set. Run 'eidos auth' to configure it.")


def load_settings() -> Settings:
    """Entry point for obtaining validated configuration."""
    return Settings()
