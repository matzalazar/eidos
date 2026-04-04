"""
eidos — intelligent document summarizer
"""

import glob
import os
import shutil
import textwrap
from pathlib import Path

import typer
from dotenv import find_dotenv

app = typer.Typer(
    name="eidos",
    help="PDF summarizer and interactive study tool.",
    add_completion=False,
    rich_markup_mode="rich",
)


def _prompt_path(text: str, default: str) -> Path:
    """Prompt for a path with Tab completion support."""
    try:
        import readline
    except ImportError:
        result = typer.prompt(text, default=default)
        return Path(os.path.expanduser(result))

    def path_completer(text: str, state: int) -> str | None:
        expanded_text = os.path.expanduser(text)
        matches = glob.glob(expanded_text + "*")
        results = []
        for m in matches:
            if os.path.isdir(m):
                results.append(m + "/")
            else:
                results.append(m)
        if text.startswith("~"):
            home = os.path.expanduser("~")
            results = [r.replace(home, "~", 1) for r in results]
        return (results + [None])[state]

    old_completer = readline.get_completer()
    try:
        readline.set_completer_delims(" \t\n;")
        readline.parse_and_bind("tab: complete")
        readline.set_completer(path_completer)
        result = typer.prompt(text, default=default)
    finally:
        readline.set_completer(old_completer)

    return Path(os.path.expanduser(result))


def _resolve_env_path() -> Path:
    """Find the existing .env file walking up from CWD, or fall back to CWD/.env."""
    found = find_dotenv(usecwd=True)
    return Path(found) if found else Path(".env")


def _echo_wrapped_detail(label: str, text: str) -> None:
    width = max(60, shutil.get_terminal_size(fallback=(100, 20)).columns)
    indent = f"  {label:<15} "
    typer.echo(
        textwrap.fill(
            text,
            width=width,
            initial_indent=indent,
            subsequent_indent=" " * 17,
            break_long_words=False,
            break_on_hyphens=False,
        )
    )


# ── Registered Commands ──────────────────────────────────────────────────────

# ruff: noqa: E402, F401, I001
# All registrations are centralized here so the panel order in --help
# is controlled explicitly. Import functions, then register in the
# exact order desired.

from eidos.commands.summarize import summarize
from eidos.commands.tutor import tutor
from eidos.commands.evaluate import evaluate
from eidos.commands.study import study_app
from eidos.commands.export import export_anki
from eidos.commands.status import status
from eidos.commands.skills import skills_app
from eidos.commands.auth import auth
from eidos.commands.config import show_config
from eidos.commands.models import models_app

# Registration order controls the panel order in --help.

# ── Summarize ─────────────────────────────────────────────────────────────────
app.command(rich_help_panel="Summarize")(summarize)

# ── Study & Review ────────────────────────────────────────────────────────────
app.command(rich_help_panel="Study & Review")(tutor)
app.command("quiz", rich_help_panel="Study & Review")(evaluate)
app.command("evaluate-me", hidden=True)(evaluate)
app.add_typer(study_app, rich_help_panel="Study & Review")

# ── Export ────────────────────────────────────────────────────────────────────
app.command("export", rich_help_panel="Export")(export_anki)

# ── Info ──────────────────────────────────────────────────────────────────────
app.command(rich_help_panel="Info")(status)
app.add_typer(skills_app, rich_help_panel="Info")

# ── Settings ──────────────────────────────────────────────────────────────────
app.command(rich_help_panel="Settings")(auth)
app.command("config", rich_help_panel="Settings")(show_config)
app.add_typer(models_app, rich_help_panel="Settings")
