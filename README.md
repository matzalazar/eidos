# eidos

<p align="center">
   <picture>
   <source media="(prefers-color-scheme: dark)" srcset="./assets/banner_dark.png">
   <source media="(prefers-color-scheme: light)" srcset="./assets/banner_light.png">
   <img alt="Eidos Banner" src="./assets/banner_light.png" width="100%">
   </picture>
</p>


[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![CI](https://github.com/matzalazar/eidos/actions/workflows/ci.yml/badge.svg)](https://github.com/matzalazar/eidos/actions/workflows/ci.yml)

A CLI tool that transforms PDF documents into structured Markdown summaries using local or cloud LLMs. Built for students and researchers who need fast, well-organized study material — and want to actively review it without leaving the terminal.

---

## Features

- **Two backends** — run fully offline with Ollama, or access hundreds of models via OpenRouter
- **Skill-based prompting** — named strategies tuned for academic, technical, legal, or concise output
- **Interactive tutor** — multi-turn chat that explains your notes and checks understanding
- **Evaluation mode** — question-and-answer quiz with per-answer scoring and a final report
- **Anki integration** — generate and review flashcards directly from your summaries
- **Directory mirroring** — processes entire folder trees, preserving structure in the output
- **YAML frontmatter** — every summary is tagged with title, source, model, skill, language, and page count
- **Smart skipping** — already-summarized files are skipped unless `--force` is passed
- **Bilingual** — English or Spanish output, set once in `.env` and applied everywhere

---

## Screenshots

![Eidos interface demo](screenshots/demo1.png)

![Eidos Anki demo](screenshots/demo2.png)

---

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) — for local inference (`--mode local`)
- An OpenRouter API key — for access to GPT-4o, Claude, Gemini, Llama, and more ([openrouter.ai/keys](https://openrouter.ai/keys)) (`--mode cloud`)

---

## Installation

```bash
git clone https://github.com/matzalazar/eidos
cd eidos
python -m venv .venv
source .venv/bin/activate  # Windows (PowerShell): .venv\\Scripts\\Activate.ps1
pip install --upgrade pip
pip install -e .
```

Then bootstrap your local configuration:

```bash
cp .env.example .env
```

If you want test tooling too:

```bash
pip install -e ".[dev]"
```

---

## Quick start

```bash
# Summarize a folder of PDFs
eidos summarize ./papers/ --mode cloud --skill academic --tags physics,exam

# Study from your notes interactively
eidos tutor ./notes/

# Get quizzed on your notes
eidos quiz ./notes/

# Generate Anki flashcards and review them
eidos export ./notes/ --output cards.csv
eidos study anki cards.csv
```

---

## Privacy, cost & limitations

- **Cloud mode sends data to a third party.** In `--mode cloud`, eidos sends extracted PDF text to OpenRouter and then to the model provider you selected. Do not use this mode with sensitive or confidential documents unless you understand and accept the risk.
- **API usage may cost money.** Cloud requests use your OpenRouter API key and may incur costs depending on your plan/limits. Monitor usage in your OpenRouter dashboard.
- **Outputs can be wrong.** LLM summaries may omit details or hallucinate. Treat results as study aids, not ground truth — verify against the original source when accuracy matters.
- **Text extraction is best-effort.** Image-only/scanned PDFs may yield little or no text. In that case, eidos will generate an empty/placeholder summary.
- **Long documents hit context limits.** Very long PDFs may exceed the model's context window (especially in local mode). Use `--chunk-pages` for long documents.

---

## Commands

### `summarize`

Processes one PDF or an entire directory tree and writes structured Markdown summaries.

```
eidos summarize <source> [options]
```

| Option | Default | Description |
|--------|---------|-------------|
| `--target`, `-t` | `TARGET_PATH` in `.env` | Output directory |
| `--mode`, `-m` | `DEFAULT_MODE` in `.env` | Backend: `local` (Ollama) or `cloud` (OpenRouter) |
| `--skill`, `-s` | `academic` | Prompting strategy. See `eidos skills list` |
| `--tags`, `-g` | — | Comma-separated tags embedded in YAML frontmatter |
| `--chunk-pages` | — | Split long PDFs into N-page chunks and combine results (map-reduce) |
| `--reduce-max-chars` | `12000` | Character budget per combine step when chunking (lower helps local models) |
| `--force`, `-f` | — | Re-process files that already have a summary |
| `--dry-run` | — | Preview what would run without writing any files |
| `--verbose`, `-v` | — | Enable debug logging |

```bash
eidos summarize paper.pdf
eidos summarize ./papers/ --target ./notes/ --mode cloud --skill technical
eidos summarize ./papers/ --tags physics,exam --force --dry-run
```

---

### `tutor`

Starts an interactive tutoring session. Loads your notes as context and opens a multi-turn chat where the model explains concepts, uses analogies, and asks follow-up questions to check understanding.

```
eidos tutor [source] [--skill SKILL] [--verbose]
```

- `source` can be a single `.md` file or a directory; if a directory, you will be prompted to pick a file or load all of them.
- Type `exit`, `quit`, `bye`, or `fin` to end the session.

```bash
eidos tutor ./notes/thermodynamics.md
eidos tutor ./notes/
```

---

### `quiz`

Starts a scored quiz session. The model asks questions one at a time based on your notes, evaluates each answer, and tracks a running score. Type `fin` to receive a final report with overall score and topics to review.

```
eidos quiz [source] [--verbose]
```

```bash
eidos quiz ./notes/thermodynamics.md
eidos quiz ./notes/
```

> Compatibility alias: `eidos evaluate-me` is still supported.

---

### `study anki`

Displays Anki flashcards interactively in the terminal. Press any key to reveal the answer; press `q` to quit.

```
eidos study anki [source.csv] [--lang en|es]
```

Accepts semicolon-delimited CSV files in `Question;Answer` format (the output of `eidos export`).
If an unsupported language is passed, eidos warns and falls back to English.

---

### `export`

Generates Anki-compatible flashcards from one or more summary files using an LLM. Output is a CSV file with one `Question;Answer` pair per line.

```
eidos export [source] [--output FILE] [--verbose]
```

```bash
eidos export ./notes/ --output cards.csv
```

After generating, import into Anki:
1. **File → Import** → select the CSV
2. Field separator: `;`
3. Allow HTML in fields: **Yes**

---

### `status`

Displays a metadata table for all summary files in a directory, reading YAML frontmatter.

```
eidos status [target] [--tag TAG] [--skill SKILL]
```

```bash
eidos status ./notes/
eidos status ./notes/ --tag exam
eidos status ./notes/ --skill academic
```

---

### `skills list`

Lists the summarization skills available for use with `eidos summarize`.

```
eidos skills list
```

| Skill | Best for |
|-------|----------|
| `academic` *(default)* | Academic papers, textbooks, study guides |
| `technical` | Code documentation, specs, API references, manuals |
| `legal` | Contracts, regulations, policy documents |
| `concise` | Any document — TL;DR under ~300 words |

> Session skills (`tutor`, `evaluator`, `anki`) are used automatically by their respective commands and do not appear here.

---

### `models`

Opens an interactive configuration menu for switching backends, models, language, and output path. All changes are persisted to `.env`.

```
eidos models              # open interactive menu
eidos models list         # list locally available Ollama models
```

---

### `auth`

Stores the OpenRouter API key in `.env`.

```
eidos auth
```

---

### `config`

Prints the current effective configuration.

```
eidos config
```

---

## Configuration

All settings are read from `.env` at startup. Each can be overridden per-command with flags.

Invalid `DEFAULT_LANG` values now fail fast at startup. Use only `en` or `es`.

---

## Sample data attribution

The example input/output files in this repository were generated from:

- MIT OpenCourseWare, **6.867 Machine Learning** (Fall 2006, Graduate)
- Lecture 5 PDF: *Linear regression, estimator bias and variance, active learning*
- Source: <https://ocw.mit.edu/courses/6-867-machine-learning-fall-2006/pages/lecture-notes/>

| Variable | Default | Description |
|----------|---------|-------------|
| `DEFAULT_MODE` | `local` | LLM backend: `local` or `cloud` |
| `DEFAULT_LANG` | `en` | Output language: `en` or `es` |
| `OLLAMA_MODEL` | `llama3` | Ollama model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OPENROUTER_API_KEY` | — | OpenRouter API key (set via `eidos auth`) |
| `OPENROUTER_MODEL` | `openai/gpt-4o-mini` | OpenRouter model ID |
| `SOURCE_PATH` | `input_pdfs` | Default source directory |
| `TARGET_PATH` | `output_summaries` | Default output directory |

Use `eidos models` to change any of these interactively.

---

## Output format

Each generated file embeds a YAML frontmatter block followed by the summary body:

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

---

## Project structure

```
eidos/
├── backends/        OllamaBackend, OpenRouterBackend — pluggable via abstract interface
├── skills/          Skill dataclass and built-in catalog
├── commands/        One module per CLI command
├── cli.py           Typer app — imports and registers commands in panel order
├── config.py        .env-backed configuration (single source of truth)
├── frontmatter.py   YAML frontmatter builder and reader
├── llm_handler.py   Skill dispatch, retry logic, multi-turn chat
├── pdf_processor.py Text and page count extraction via pypdf
├── sanitizer.py     Unicode → ASCII, filesystem-safe name conversion
└── tree_builder.py  Recursive PDF enumeration — pure, no side effects

tests/               pytest suite — 80 tests across all modules
docs/
├── 01_architecture.md   Pipelines, module map, configuration, output format
├── 02_modules.md        Per-module reference (interfaces, behaviour, edge cases)
└── 03_extending.md      How to add skills, backends, and commands
```

For implementation details and extension guides, see the [`docs/`](docs/) directory.

---

## License

MIT © 2026 Matías Zalazar
