# eidos — Module Reference

Detailed documentation for each module in the `eidos/` package.

---

## `config.py`

Single source of truth for runtime settings. Uses `pydantic-settings` to load and
validate values from environment variables (backed by `.env` via `python-dotenv`).

```python
settings = load_settings()

settings.default_mode          # "local" | "cloud"
settings.default_lang          # "en" | "es"
settings.ollama_model          # e.g. "llama3"
settings.ollama_base_url       # e.g. "http://localhost:11434"
settings.openrouter_api_key    # str  (empty string if unset)
settings.openrouter_model      # e.g. "openai/gpt-4o-mini"
settings.openrouter_max_tokens # int  (caps output length in cloud mode)
settings.source_path           # Path
settings.target_path           # Path
```

`settings.validate_router()` raises `ValueError` if `openrouter_api_key` is unset.
`settings.resolve_lang(lang)` normalizes a language code to a supported value, falling
back to `"en"` for anything not in `SUPPORTED_LANGS`.

In cloud mode, `openrouter_max_tokens` limits the maximum output length per request.
If chunked summarization results look truncated, increase `OPENROUTER_MAX_TOKENS`.

---

## `llm_handler.py`

`LLMHandler` is the central orchestrator. It holds a `Skill` and a `Backend` and
exposes three public methods.

```python
handler = LLMHandler(mode="cloud", skill="academic", lang="en")
```

**`summarize(text: str) -> str`**

Batch processing path. Calls `skill.build_system_prompt(lang)` and
`skill.build_message(text, lang)`, then dispatches to `backend.generate()`. Retries
up to 3 attempts on transient failure with delays of 0 s, 2 s, and 8 s. Raises
`RuntimeError` if all attempts are exhausted. Returns a fixed placeholder string if
`text` is empty or whitespace-only.

**`chat(messages: list[dict]) -> str`**

Interactive path. Passes the full conversation history to `backend.generate_chat()`.
No retry — the user can re-send if something goes wrong.

**`combine_summaries(summaries: list[str], max_chars: int = 12000) -> str`**

Map-reduce path. Merges multiple partial summaries (for example from chunked PDFs)
into one coherent final summary. Uses iterative reduction to keep prompts under an
approximate character budget.

**Other methods:**

- `extract_tags(text)` — sends the first 4 000 characters to the LLM with a tagger
  system prompt and returns 3–5 lowercase tags. Returns an empty list on any failure
  so it never aborts a summarization job.
- `build_initial_message(text)` — formats the opening user turn for an interactive
  session using the active skill's `user_template`.

**Properties:** `model_name`, `skill_name`, `lang`.

---

## `pdf_processor.py`

Thin wrapper around `pypdf.PdfReader`.

```python
result = PDFProcessor.extract(path)
result.text   # str — all pages joined with "\n"
result.pages  # int — total page count
```

For chunked summarization, use:

```python
pages_result = PDFProcessor.extract_pages(path)
pages_result.page_texts  # list[str] — one entry per page
pages_result.pages       # int — total page count
```

Raises `RuntimeError` with the filename included in the message on unreadable files.
Handles pages with `None` text gracefully (treated as empty string).

---

## `frontmatter.py`

**`build(**kwargs) -> str`**

Returns a YAML frontmatter block as a string, including the closing `---` delimiter
and a trailing newline, ready to be prepended to the summary body.

Fields written: `title`, `source`, `created` (ISO 8601), `tags`, `skill`, `model`,
`mode`, `lang`, `pages`.

**`read(path: Path) -> dict`**

Parses the YAML block from a `.md` file. Returns an empty dict if the file has no
frontmatter or if parsing fails — never raises.

---

## `sanitizer.py`

**`sanitize(name: str, max_length: int = 80) -> str`**

Converts arbitrary strings to filesystem-safe ASCII names:

1. Unicode normalization (NFKD): `é → e`, `ñ → n`, `º → o`
2. Non-alphanumeric characters replaced with `_`
3. Consecutive separators collapsed to one
4. Leading/trailing separators stripped
5. Result truncated to `max_length` characters

Returns `"untitled"` for empty or whitespace-only input.

Used by `tree_builder` to map source paths to output paths.

---

## `tree_builder.py`

**`walk(source: Path, target: Path, force: bool = False)`**

Pure generator. Yields `(src_file, dst_file, status)` tuples for every PDF found
recursively under `source`:

- `src_file` — absolute path to the original PDF
- `dst_file` — mirrored path under `target` with sanitized name and `.md` extension
- `status` — `"pending"` if the output file does not exist (or `force=True`),
  `"done"` if it already exists

Does not create directories or write files. All I/O is the caller's responsibility.

---

## `logger.py`

Loguru-based logger with compact, symbol-formatted output:

| Symbol | Level |
|---|---|
| `[.]` | DEBUG |
| `[i]` | INFO |
| `[-]` | SUCCESS |
| `[!]` | WARNING |
| `[x]` | ERROR |
| `[!!]` | CRITICAL |

All output goes to **stderr** so it does not interfere with piped or redirected stdout.
Verbosity is set at startup: DEBUG when `--verbose` is passed, INFO otherwise.

---

## `backends/base.py`

Abstract base class that all backends must implement:

```python
class Backend(ABC):
    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @abstractmethod
    def generate(self, *, system: str, message: str) -> str: ...

    @abstractmethod
    def generate_chat(self, *, system: str, messages: list[dict[str, Any]]) -> str: ...
```

`messages` in `generate_chat` is a list of `{"role": "user"|"assistant", "content": str}`
dicts in chronological order.

Both methods raise `RuntimeError` on unrecoverable errors.

---

## `backends/local.py` — `OllamaBackend`

Wraps `ollama.chat()`. The system turn is prepended to the messages list explicitly,
since Ollama's native API supports conversation history.

| Method | Temperature | Top-p |
|---|---|---|
| `generate()` | 0.4 | 0.9 |
| `generate_chat()` | 0.7 | 0.9 |

`model_name` is loaded once in `__init__` from `settings.ollama_model` and stored in
the backend instance. Changes made with `eidos models` apply to new backend instances
(for example, on the next command run).

---

## `backends/router.py` — `OpenRouterBackend`

Wraps `openai.OpenAI` with `base_url="https://openrouter.ai/api/v1"`. Validates the
API key at construction time via `settings.validate_router()`.

OpenRouter exposes an OpenAI-compatible API, so any model available on the platform
can be selected via `OPENROUTER_MODEL` (e.g. `anthropic/claude-sonnet-4-5`,
`meta-llama/llama-3.3-70b-instruct`, `google/gemini-2.0-flash-001`). The full model
catalog is available at [openrouter.ai/models](https://openrouter.ai/models).

For `generate_chat()`, the system prompt is prepended as the first message in the
standard OpenAI messages list format — no role mapping is needed since the API is
OpenAI-compatible end to end.

| Method | Temperature |
|---|---|
| `generate()` | 0.4 |
| `generate_chat()` | 0.7 |

---

## `skills/base.py`

**`Skill` — frozen dataclass**

```python
@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    system_prompt: str    # persona + rules; must NOT include a language rule
    user_template: str    # must contain the literal {text} placeholder
```

**`build_system_prompt(lang: str) -> str`**

Appends the appropriate language rule from `_LANG_RULES` to the system prompt.
Language rules are kept separate from skill definitions so skills remain
language-neutral.

**`build_message(text: str, lang: str) -> str`**

Formats `user_template` with the document text and appends a final reminder
from `_REMINDERS` in the target language.

**`ui(lang: str, key: str) -> str`**

Returns a localized UI string from `_UI_STRINGS`. Falls back to English for unknown
languages or keys. This function centralizes all user-facing interactive session labels
(spinners, prompts, exit hints) so the session is bilingual end-to-end without string
literals scattered across command modules.

---

## `skills/catalog.py`

Built-in skill definitions and the registry used by the rest of the application.

**Summarization skills** (available via `eidos summarize --skill`):

| Name | Best for |
|---|---|
| `academic` *(default)* | Academic papers, textbooks, study guides |
| `technical` | Code documentation, specs, API references, manuals |
| `legal` | Contracts, regulations, policy documents |
| `concise` | Any document — TL;DR under ~300 words |

**Session skills** (used automatically by their commands, not listed in `eidos skills list`):

| Name | Used by |
|---|---|
| `tutor` | `eidos tutor` |
| `evaluator` | `eidos evaluate-me` |
| `anki` | `eidos export` |

**Registry API:**

```python
catalog.get("academic")   # → Skill; raises ValueError for unknown names
catalog.DEFAULT           # "academic"
catalog.SESSION_SKILLS    # {"tutor", "evaluator", "anki"}
```

---

## `commands/helpers.py`

**`_load_session_content(source, lang, settings) -> tuple[str, str]`**

Shared loader for interactive commands (`tutor`, `evaluate-me`). Handles:

- Interactive source path selection if `source` is None
- Directory browsing with numbered file picker
- Frontmatter stripping from each `.md` file
- Optional multi-file concatenation

Returns `(content, display_name)`.
