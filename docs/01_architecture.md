# eidos — Architecture

## What it does

eidos reads PDF files, sends their text to an LLM, and writes structured Markdown summaries
with embedded YAML frontmatter. It also supports interactive study and evaluation sessions
that load those summaries as context for a multi-turn conversation.

Two pipelines share the same infrastructure.

---

## Pipelines

### Summarization

```
PDF file(s)
    └── tree_builder.walk()      enumerate PDFs → (src, dst, status) tuples
    └── PDFProcessor.extract()   extract text + page count
    └── Skill                    build system prompt + user message
    └── LLMHandler.summarize()   dispatch to backend with retry (0 s, 2 s, 8 s)
    └── Backend                  call Ollama or OpenRouter API
    └── frontmatter.build()      wrap output in YAML metadata block
    └── .md file written to disk
```

For long documents, `eidos summarize` can run in a chunked map-reduce mode:

```
PDFProcessor.extract_pages()     extract per-page text
    └── chunk loop              summarize each chunk via LLMHandler.summarize()
    └── LLMHandler.combine_summaries()   merge chunk summaries into a final summary
```

In cloud mode, the maximum output length for each chunk summary and the final combined
summary is capped by `OPENROUTER_MAX_TOKENS`. If results look cut off, increase it.

### Interactive (tutor / evaluate-me)

```
.md file(s)
    └── _load_session_content()  strip frontmatter, concatenate bodies
    └── Skill.build_message()    inject notes as the opening user turn
    └── LLMHandler.chat()        multi-turn dispatch (no retry)
    └── Backend.generate_chat()  Ollama or OpenRouter
    └── terminal loop
```

---

## Module map

```
eidos/
├── cli.py              Typer app. Imports commands from eidos/commands/ and
│                       registers them in panel order. Owns CLI-level helpers
│                       (_prompt_path, _echo_wrapped_detail, _resolve_env_path).
├── main.py             Entry point. Loads .env before importing cli, then
│                       delegates to cli.app.
├── config.py           Pydantic-settings Config class. Single source of truth
│                       for all runtime settings.
├── llm_handler.py      Orchestrates Skill + Backend. Handles retry logic for
│                       batch summarization and stateless multi-turn chat.
├── pdf_processor.py    Text and page count extraction via pypdf.
│                       Returns PDFResult(text, pages).
├── frontmatter.py      YAML frontmatter builder (build) and reader (read).
├── sanitizer.py        Unicode → ASCII, filesystem-safe filename conversion.
├── tree_builder.py     Recursive PDF enumeration. Pure generator — no I/O side
│                       effects. Yields (src_file, dst_file, status) tuples.
├── logger.py           Loguru-based logger with compact symbol formatting.
│                       Emits to stderr to avoid polluting piped stdout.
│
├── backends/
│   ├── base.py         Abstract Backend interface (ABC).
│   ├── local.py        OllamaBackend — wraps ollama.chat().
│   └── router.py       OpenRouterBackend — wraps openai.OpenAI pointed at openrouter.ai.
│
├── skills/
│   ├── base.py         Skill frozen dataclass, language injection logic,
│   │                   and the _UI_STRINGS bilingual dictionary.
│   └── catalog.py      Built-in skill definitions and registry. Exposes
│                       get(name), DEFAULT, and SESSION_SKILLS.
│
└── commands/
    ├── helpers.py      _load_session_content() — shared loader for interactive
    │                   commands. Handles file picking and frontmatter stripping.
    ├── summarize.py    eidos summarize
    ├── tutor.py        eidos tutor
    ├── evaluate.py     eidos evaluate-me
    ├── study.py        eidos study anki
    ├── export.py       eidos export
    ├── status.py       eidos status
    ├── skills.py       eidos skills list
    ├── auth.py         eidos auth
    ├── config.py       eidos config
    └── models.py       eidos models
```

---

## Command registry

`cli.py` imports each command function from its module and registers it with an explicit
panel label. The registration order determines the order of panels in `eidos --help`.

| Panel | Commands |
|---|---|
| Summarize | `summarize` |
| Study & Review | `tutor`, `evaluate-me`, `study anki` |
| Export | `export` |
| Info | `status`, `skills list` |
| Settings | `auth`, `config`, `models` / `models list` |

---

## Configuration

All settings are backed by environment variables, loaded from `.env` via `python-dotenv`
and validated by `pydantic-settings`. `config.py` is the single source of truth.

| Variable | Default | Description |
|---|---|---|
| `DEFAULT_MODE` | `local` | LLM backend: `local` (Ollama) or `cloud` (OpenRouter) |
| `DEFAULT_LANG` | `en` | Output language: `en` or `es` |
| `OLLAMA_MODEL` | `llama3` | Ollama model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OPENROUTER_API_KEY` | — | OpenRouter API key |
| `OPENROUTER_MODEL` | `openai/gpt-4o-mini` | OpenRouter model ID (e.g. `anthropic/claude-sonnet-4-5`) |
| `OPENROUTER_MAX_TOKENS` | `2048` | Max output tokens per response (raise if summaries get truncated) |
| `SOURCE_PATH` | `input_pdfs` | Default source directory |
| `TARGET_PATH` | `output_summaries` | Default output directory |

`Config.validate_router()` raises `ValueError` if `OPENROUTER_API_KEY` is unset when
cloud mode is requested.

---

## Output format

Every generated file embeds a YAML frontmatter block followed by the summary body:

```markdown
---
title: Introduction to Thermodynamics
source: physics/thermo_intro.pdf
created: 2026-03-28T15:30:00
tags:
  - exam
  - physics
skill: academic
model: openai/gpt-4o-mini
mode: cloud
lang: en
pages: 42
---

## Overview

...
```

`frontmatter.read()` parses this block back for `eidos status` and the session loader.
