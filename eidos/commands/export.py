from pathlib import Path
from typing import Annotated, Optional

import typer
from loguru import logger

from eidos.cli import _echo_wrapped_detail, _prompt_path
from eidos.config import load_settings
from eidos.llm_handler import LLMHandler
from eidos.logger import configure_logging


def _normalize_anki_cards(raw: str) -> list[str]:
    """Normalize LLM output into strict `Question;Answer` lines.

    - Drops empty lines, comments, and code fences.
    - Keeps only lines containing a semicolon separator.
    - Ensures both question and answer are non-empty.
    """
    cards: list[str] = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            continue
        if stripped.startswith("```"):
            continue
        if ";" not in stripped:
            continue
        question, answer = stripped.split(";", 1)
        question = question.strip()
        answer = answer.strip()
        if not question or not answer:
            continue
        cards.append(f"{question};{answer}")
    return cards


def export_anki(
    source: Annotated[Optional[Path], typer.Argument(help="Source .md file or folder.")] = None,
    output: Annotated[
        Optional[Path], typer.Option("--output", "-o", help="Output .csv file path.")
    ] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """Generate Anki flashcards (Question;Answer) from summaries."""
    configure_logging(verbose)
    settings = load_settings()

    # 1. Path Selection
    if source is None:
        typer.echo("")
        typer.echo(typer.style("  Anki Export Setup", fg=typer.colors.CYAN, bold=True))
        typer.echo("  " + "-" * 17)
        source = _prompt_path(
            "  Enter Source (.md file or folder)", default=str(settings.target_path)
        )

    if not source.exists():
        logger.error(f"Source path does not exist: {source}")
        raise typer.Exit(code=1)

    if source.is_file():
        files = [source]
    else:
        files = sorted(source.rglob("*.md"))

    if not files:
        logger.warning(f"No markdown files found in {source}")
        return

    if output is None:
        default_out = (
            source.parent / "anki_cards.csv" if source.is_file() else source / "anki_cards.csv"
        )
        output = _prompt_path("  Enter Output .csv file", default=str(default_out))

    # 2. Preview
    typer.echo("")
    typer.echo(typer.style("  Anki Export Action", fg=typer.colors.CYAN, bold=True))
    typer.echo("  " + "-" * 18)
    _echo_wrapped_detail("Source", str(source))
    _echo_wrapped_detail("Output", str(output))
    typer.echo(f"  Files to read    : {len(files)}")
    typer.echo("")

    if not typer.confirm("  Proceed?", default=True):
        typer.echo("\nAborted.")
        return

    # 3. Process
    llm = LLMHandler(mode=settings.default_mode, skill="anki", lang=settings.default_lang)
    all_cards = []

    for f in files:
        logger.info(f"Reading {f.name}...")
        try:
            content = f.read_text(encoding="utf-8")
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    content = parts[2].strip()

            cards_raw = llm.summarize(content)
            cards = _normalize_anki_cards(cards_raw)
            if not cards:
                logger.warning(f"No valid cards generated for: {f.name}")
                continue
            all_cards.extend(cards)
            logger.success(f"Generated cards for: {f.name}")
        except Exception as exc:
            logger.error(f"Error processing {f.name}: {exc}")

    # 4. Save
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("\n".join(all_cards) + "\n", encoding="utf-8")
        logger.success(f"Done! Anki cards saved to {output.name}")
        typer.echo("")
        typer.echo("  Import Instructions:")
        typer.echo("  1. Open Anki -> Import File")
        typer.echo(f"  2. Select {output.name}")
        typer.echo("  3. Field separator: ;")
        typer.echo("  4. Allow HTML in fields: Yes\n")
    except Exception as exc:
        logger.error(f"Failed to save output: {exc}")
        raise typer.Exit(code=1) from exc
