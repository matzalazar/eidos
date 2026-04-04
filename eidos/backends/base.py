from abc import ABC, abstractmethod
from typing import Any


class Backend(ABC):
    """Common interface for all LLM backends."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Human-readable model identifier (for frontmatter metadata)."""
        ...

    @abstractmethod
    def generate(self, *, system: str, message: str) -> str:
        """Send a prompt and return the generated text.

        Args:
            system:  System instruction / persona.
            message: User-turn content (the document + task description).

        Raises:
            RuntimeError: On any unrecoverable API or connection error.
        """
        ...

    @abstractmethod
    def generate_chat(self, *, system: str, messages: list[dict[str, Any]]) -> str:
        """Send a multi-turn conversation and return the model's next response.

        Args:
            system:   System instruction / persona.
            messages: List of {"role": "user"|"assistant", "content": str} dicts
                      in chronological order.

        Raises:
            RuntimeError: On any unrecoverable API or connection error.
        """
        ...
