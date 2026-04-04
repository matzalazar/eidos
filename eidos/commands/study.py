from pathlib import Path
from typing import Annotated, Optional

import typer
from loguru import logger

from eidos.cli import _prompt_path
from eidos.config import SUPPORTED_LANGS, load_settings
from eidos.logger import configure_logging
from eidos.skills.base import ui

study_app: typer.Typer = typer.Typer(
    name="study",
    help="Review flashcards and notes interactively.",
)


@study_app.callback()
def study_callback() -> None:
    """Review flashcards and notes interactively."""


@study_app.command("anki")
def study_anki(
    source: Annotated[Optional[Path], typer.Argument(help="Anki .csv file to review.")] = None,
    lang: Annotated[
        Optional[str], typer.Option("--lang", "-l", help="Output language (en/es).")
    ] = None,
) -> None:
    """Review Anki cards interactively in the terminal."""
    configure_logging()
    settings = load_settings()
    if lang and lang.strip().lower() not in SUPPORTED_LANGS:
        logger.warning(ui("en", "lang_fallback_warning").format(lang=lang))
    resolved_lang = settings.resolve_lang(lang)

    if source is None:
        setup_title = ui(resolved_lang, "anki_setup_title")
        typer.echo("")
        typer.echo(typer.style(f"  {setup_title}", fg=typer.colors.CYAN, bold=True))
        typer.echo("  " + "-" * len(setup_title))
        source = _prompt_path(
            f"  {ui(resolved_lang, 'anki_enter_file')}",
            default=str(settings.target_path / "anki_cards.csv"),
        )

    if not source.exists() or not source.is_file():
        logger.error(ui(resolved_lang, "anki_file_not_found").format(path=source))
        return

    try:
        lines = [
            line.strip() for line in source.read_text(encoding="utf-8").splitlines() if line.strip()
        ]
        cards = []

        use_semicolon = False
        for line in lines:
            if not line.startswith("#"):
                if ";" in line:
                    use_semicolon = True
                break

        if use_semicolon:
            for line in lines:
                if ";" in line and not line.startswith("#"):
                    parts = line.split(";", 1)
                    if len(parts) == 2:
                        cards.append((parts[0].strip(), parts[1].strip()))
        else:
            filtered_lines = [line for line in lines if not line.startswith("#")]
            for i in range(0, len(filtered_lines) - 1, 2):
                q = filtered_lines[i]
                a = filtered_lines[i + 1]
                cards.append((q, a))

    except Exception as exc:
        logger.error(ui(resolved_lang, "anki_read_failed").format(error=exc))
        return

    if not cards:
        logger.warning(ui(resolved_lang, "anki_no_cards"))
        return

    typer.echo("")
    typer.echo(
        typer.style(
            f"  {ui(resolved_lang, 'anki_flashcards_title').format(name=source.name)}",
            fg=typer.colors.CYAN,
            bold=True,
        )
    )
    typer.echo(f"  {len(cards)} {ui(resolved_lang, 'anki_cards_found')}\n")

    sep = "─" * 44

    for i, (q, a) in enumerate(cards, 1):
        # Show Question
        typer.echo(f"  {sep}")
        typer.echo(
            f"  {ui(resolved_lang, 'anki_card_label')} {i}/{len(cards)} — "
            + typer.style(ui(resolved_lang, "anki_question_label"), fg=typer.colors.CYAN)
        )
        typer.echo(f"  {sep}")
        typer.echo(f"\n  {typer.style(q, fg=typer.colors.YELLOW)}\n")

        key = typer.getchar()
        if key.lower() == "q":
            break

        # Show Answer
        typer.echo(f"  {sep}")
        typer.echo(
            f"  {ui(resolved_lang, 'anki_card_label')} {i}/{len(cards)} — "
            + typer.style(ui(resolved_lang, "anki_answer_label"), fg=typer.colors.GREEN)
        )
        typer.echo(f"  {sep}")
        typer.echo(f"\n  {typer.style(a, fg=typer.colors.GREEN)}\n")
        typer.echo(f"  {ui(resolved_lang, 'anki_next_card')}\n")

        key = typer.getchar()
        if key.lower() == "q":
            break

    typer.echo(
        typer.style(
            f"\n  {ui(resolved_lang, 'anki_session_finished')}\n", fg=typer.colors.YELLOW, bold=True
        )
    )
