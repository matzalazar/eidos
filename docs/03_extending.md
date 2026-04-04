# eidos — Extension Guide

How to add skills, backends, and commands.

---

## Adding a skill

Skills are defined in `eidos/skills/catalog.py`. Each skill is a `Skill` frozen
dataclass with four fields.

**1. Define the skill:**

```python
# eidos/skills/catalog.py

RESEARCH = Skill(
    name="research",
    description="Research papers — methodology, results, and conclusions.",
    system_prompt=(
        "You are an expert research analyst specializing in academic papers. "
        "Your mission is to extract methodology, key findings, and conclusions.\n\n"
        "RULES:\n"
        "1. Lead with a one-paragraph abstract in your own words.\n"
        "2. Separate methodology, results, and conclusions clearly.\n"
        "3. Flag limitations or caveats explicitly.\n"
        # Do NOT add a language rule here. It is injected automatically
        # by build_system_prompt(lang) at call time.
    ),
    user_template=(
        "Analyze the following research paper and extract its key components:\n\n{text}"
        # {text} is required — it is replaced with the document content at call time.
    ),
)
```

**2. Register it in `CATALOG`:**

```python
CATALOG: dict[str, Skill] = {
    s.name: s for s in [ACADEMIC, TECHNICAL, LEGAL, CONCISE, TUTOR, EVALUATOR, ANKI, RESEARCH]
}
```

That's all. The skill is now available via `eidos summarize --skill research` and
appears in `eidos skills list`.

**Session skills** (used by interactive commands rather than `summarize`) should also be
added to `SESSION_SKILLS` so they are excluded from the summarization skills listing:

```python
SESSION_SKILLS: set[str] = {"tutor", "evaluator", "anki", "my_session_skill"}
```

---

## Adding a backend

Backends live in `eidos/backends/`. Each backend must subclass `Backend` from
`backends/base.py` and implement three members.

**1. Create the backend file:**

```python
# eidos/backends/anthropic.py

from eidos.backends.base import Backend
from eidos.config import load_settings


class AnthropicBackend(Backend):

    def __init__(self) -> None:
        import anthropic
        settings = load_settings()
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    @property
    def model_name(self) -> str:
        return load_settings().anthropic_model

    def generate(self, *, system: str, message: str) -> str:
        try:
            response = self._client.messages.create(
                model=self.model_name,
                max_tokens=4096,
                system=system,
                messages=[{"role": "user", "content": message}],
            )
            return response.content[0].text
        except Exception as e:
            raise RuntimeError(f"Anthropic error: {e}") from e

    def generate_chat(self, *, system: str, messages: list[dict]) -> str:
        try:
            response = self._client.messages.create(
                model=self.model_name,
                max_tokens=4096,
                system=system,
                messages=messages,
            )
            return response.content[0].text
        except Exception as e:
            raise RuntimeError(f"Anthropic error: {e}") from e
```

**2. Register it in `_make_backend` inside `llm_handler.py`:**

```python
def _make_backend(mode: str) -> Backend:
    if mode == "cloud":
        return OpenRouterBackend()
    if mode == "anthropic":
        return AnthropicBackend()
    return OllamaBackend()
```

**3. Add any required settings to `config.py`** using the same pydantic-settings pattern
as existing fields (see `openrouter_api_key` / `openrouter_model` for a reference
example), and add the corresponding entries to `.env.example`.

The new backend is now selectable via `eidos summarize --mode anthropic` or by setting
`DEFAULT_MODE=anthropic` in `.env`.

---

## Adding a command

Commands live in `eidos/commands/`. Each command is a standalone function decorated
with Typer conventions.

**1. Create the command module:**

```python
# eidos/commands/wordcount.py

from pathlib import Path

import typer

from eidos.frontmatter import read


def wordcount(
    target: Path = typer.Argument(
        None,
        help="Directory containing summary files.",
        show_default=False,
    ),
) -> None:
    """Count words across all summaries in a directory."""
    target = target or Path(".")
    md_files = list(target.rglob("*.md"))
    if not md_files:
        typer.echo("No .md files found.")
        raise typer.Exit(1)

    total = 0
    for f in md_files:
        text = f.read_text(encoding="utf-8")
        fm = read(f)
        # Strip frontmatter block before counting
        body = text.split("---", 2)[-1] if text.startswith("---") else text
        total += len(body.split())

    typer.echo(f"{total:,} words across {len(md_files)} files.")
```

**2. Register it in `cli.py`:**

```python
from eidos.commands.wordcount import wordcount

app.command(rich_help_panel="Info")(wordcount)
```

The command is now available as `eidos wordcount` and appears under the Info panel in
`eidos --help`.

For commands that need a sub-application (like `eidos study anki`), use
`typer.Typer()` in the module and `app.add_typer()` in `cli.py`, following the same
pattern as `study_app` or `skills_app`.
