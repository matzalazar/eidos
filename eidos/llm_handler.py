import time
from typing import Any

from eidos.backends.base import Backend
from eidos.backends.local import OllamaBackend
from eidos.backends.router import OpenRouterBackend
from eidos.config import load_settings
from eidos.logger import get_logger
from eidos.skills import catalog
from eidos.skills.base import Skill

log = get_logger()

# Seconds to wait between retry attempts (total: 3 attempts)
_RETRY_DELAYS = (2, 8)


def _make_backend(mode: str) -> Backend:
    if mode == "cloud":
        return OpenRouterBackend()
    return OllamaBackend()


class LLMHandler:
    def __init__(
        self,
        mode: str | None = None,
        skill: str | None = None,
        lang: str = "en",
    ) -> None:
        settings = load_settings()
        self._mode = mode or settings.default_mode
        self._backend: Backend = _make_backend(self._mode)
        self._skill: Skill = catalog.get(skill or catalog.DEFAULT)
        self._lang = settings.resolve_lang(lang)

    @property
    def model_name(self) -> str:
        return self._backend.model_name

    @property
    def skill_name(self) -> str:
        return self._skill.name

    @property
    def lang(self) -> str:
        return self._lang

    def extract_tags(self, text: str) -> list[str]:
        """Extract 3-5 lowercase tags from text using the LLM.

        Returns an empty list on any failure so the caller can proceed
        without tags rather than aborting the whole job.
        """
        system = (
            "You are a document tagger. "
            "Extract 3 to 5 short, lowercase, single-word or hyphenated tags "
            "that best describe the subject of the given text. "
            "Output ONLY a comma-separated list of tags, nothing else. "
            "Example output: physics, thermodynamics, exam, equations"
        )
        try:
            response = self._backend.generate(system=system, message=text[:4000])
            return [t.strip().lower() for t in response.split(",") if t.strip()]
        except Exception as e:
            log.debug(f"Failed to extract tags: {e}")
            return []

    def build_initial_message(self, text: str) -> str:
        """Build the opening user message for an interactive session."""
        return self._skill.build_message(text, lang=self._lang)

    def chat(self, messages: list[dict[str, Any]]) -> str:
        """Send a multi-turn conversation and return the model's response.

        No retry — designed for interactive use where the user can simply
        re-send their message if something goes wrong.

        Raises:
            RuntimeError: On any backend error.
        """
        system = self._skill.build_system_prompt(lang=self._lang)
        return self._backend.generate_chat(system=system, messages=messages)

    def _generate_with_retry(self, *, system: str, message: str) -> str:
        """Call backend.generate() with retry on transient failures."""
        last_error: Exception = RuntimeError("No retries configured")
        for attempt, delay in enumerate([0, *_RETRY_DELAYS]):
            if delay:
                log.warning(f"Retry {attempt}/{len(_RETRY_DELAYS)} — waiting {delay}s…")
                time.sleep(delay)
            try:
                return self._backend.generate(system=system, message=message)
            except Exception as e:
                last_error = e
                log.warning(f"Attempt {attempt + 1} failed: {e}")

        raise RuntimeError(
            f"LLM failed after {len(_RETRY_DELAYS) + 1} attempts: {last_error}"
        ) from last_error

    def summarize(self, text: str) -> str:
        """Generate a structured summary with retry on transient failures.

        Raises:
            RuntimeError: If all retry attempts are exhausted.
        """
        if not text.strip():
            return "*No extractable text found in this document.*"

        message = self._skill.build_message(text, lang=self._lang)
        system = self._skill.build_system_prompt(lang=self._lang)
        return self._generate_with_retry(system=system, message=message)

    def combine_summaries(self, summaries: list[str], *, max_chars: int = 12_000) -> str:
        """Combine multiple partial summaries into a single coherent summary.

        Designed for long PDFs summarized in chunks (map-reduce). Uses iterative
        reduction to keep prompts under a rough character budget.
        """
        cleaned = [s.strip() for s in summaries if s.strip()]
        if not cleaned:
            return "*No extractable text found in this document.*"

        if len(cleaned) == 1:
            return cleaned[0]

        if max_chars < 1:
            raise ValueError("max_chars must be >= 1")

        system = (
            self._skill.build_system_prompt(lang=self._lang)
            + "\n\n"
            + "You will be given multiple partial summaries from consecutive parts of the same document. "
            + "Merge them into a single, coherent, well-structured summary.\n"
            + "RULES:\n"
            + "1. Deduplicate repeated points.\n"
            + "2. Preserve important details and definitions.\n"
            + "3. Keep a clean Markdown structure (headings/lists/tables where appropriate).\n"
            + "4. Do NOT mention chunks, parts, or page ranges.\n"
        )

        # Reserve some budget for instructions and separators.
        budget = max(1, max_chars - 1500)
        sep = "\n\n---\n\n"

        def make_batches(items: list[str]) -> list[list[str]]:
            batches: list[list[str]] = []
            current: list[str] = []
            current_len = 0

            for item in items:
                extra = len(item) + (len(sep) if current else 0)
                if current and current_len + extra > budget:
                    batches.append(current)
                    current = [item]
                    current_len = len(item)
                else:
                    current.append(item)
                    current_len += extra

            if current:
                batches.append(current)
            return batches

        stage = 0
        current = cleaned
        while len(current) > 1:
            stage += 1
            if stage > 20:
                raise RuntimeError("Failed to reduce summaries within 20 stages.")

            batches = make_batches(current)
            if len(batches) == 1:
                log.info(f"Combine stage {stage}: merging {len(batches[0])} summaries → final")
                message = (
                    "Merge the following partial summaries into one unified summary:\n\n"
                    + sep.join(batches[0])
                )
                return self._generate_with_retry(system=system, message=message)

            log.info(f"Combine stage {stage}: {len(current)} summaries → {len(batches)} batches")
            next_round: list[str] = []
            for i, batch in enumerate(batches, 1):
                log.info(f"  Batch {i}/{len(batches)} ({len(batch)} summaries)…")
                message = (
                    "Merge the following partial summaries into one unified summary:\n\n"
                    + sep.join(batch)
                )
                next_round.append(self._generate_with_retry(system=system, message=message))
            current = next_round

        return current[0]
