from pathlib import Path
from typing import Annotated, Optional

import typer
from loguru import logger

from eidos.cli import _echo_wrapped_detail
from eidos.commands.helpers import _load_session_content
from eidos.config import load_settings
from eidos.llm_handler import LLMHandler
from eidos.logger import configure_logging
from eidos.skills.base import ui


def tutor(
    source: Annotated[Optional[Path], typer.Argument(help="Summary file or folder.")] = None,
    skill: Annotated[
        str, typer.Option("--skill", "-s", help="Skill to use for the session.")
    ] = "tutor",
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """Start an interactive tutoring session from your notes."""
    configure_logging(verbose)
    settings = load_settings()
    lang = settings.default_lang

    result = _load_session_content(
        source,
        setup_title=ui(lang, "tutor_setup_title"),
        dir_title=ui(lang, "tutor_dir_title"),
        all_label=ui(lang, "tutor_all_label"),
        select_prompt=ui(lang, "tutor_select_file"),
        lang=lang,
        add_file_headers=True,
    )
    if result is None:
        raise typer.Exit(code=1)
    content, source_display = result

    llm = LLMHandler(mode=settings.default_mode, skill=skill, lang=lang)

    title = ui(lang, "tutor_title")
    typer.echo("")
    typer.echo(typer.style(f"  {title}", fg=typer.colors.CYAN, bold=True))
    typer.echo(f"  {'-' * len(title)}")
    _echo_wrapped_detail(ui(lang, "source_label"), source_display)
    _echo_wrapped_detail(ui(lang, "skill_label"), llm.skill_name)
    typer.echo(f"  {ui(lang, 'exit_hint')}\n")

    messages = [{"role": "user", "content": llm.build_initial_message(content)}]

    typer.echo(f"  {ui(lang, 'loading_session')}...")
    try:
        response = llm.chat(messages)
        messages.append({"role": "assistant", "content": response})
        typer.echo(
            f"\n{typer.style(ui(lang, 'tutor_label'), fg=typer.colors.YELLOW, bold=True)}\n{response}\n"
        )
    except Exception as exc:
        logger.error(f"Failed to start session: {exc}")
        return

    exit_words = {"exit", "quit", "bye", "fin"}
    if lang == "es":
        exit_words.add("salir")
    tutor_label = ui(lang, "tutor_label")
    you_label = ui(lang, "you")

    while True:
        try:
            user_input = typer.prompt(f"  {you_label}")

            if user_input.lower() in exit_words:
                typer.echo(
                    f"\n  {typer.style(ui(lang, 'session_ended_tutor'), fg=typer.colors.YELLOW, bold=True)}\n"
                )
                break

            if not user_input.strip():
                continue

            messages.append({"role": "user", "content": user_input})

            typer.echo(f"  {ui(lang, 'thinking_tutor')}...")
            response = llm.chat(messages)
            messages.append({"role": "assistant", "content": response})
            typer.echo(
                f"\n{typer.style(tutor_label, fg=typer.colors.YELLOW, bold=True)}\n{response}\n"
            )

        except KeyboardInterrupt:
            typer.echo(
                f"\n  {typer.style(ui(lang, 'session_ended'), fg=typer.colors.YELLOW, bold=True)}\n"
            )
            break
        except Exception as exc:
            logger.error(f"Error during chat: {exc}")
            break
