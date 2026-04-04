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


def evaluate(
    source: Annotated[Optional[Path], typer.Argument(help="Summary file or folder.")] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """Run a scored quiz session on your notes."""
    configure_logging(verbose)
    settings = load_settings()
    lang = settings.default_lang

    result = _load_session_content(
        source,
        setup_title=ui(lang, "eval_setup_title"),
        dir_title=ui(lang, "eval_dir_title"),
        all_label=ui(lang, "eval_all_label"),
        select_prompt=ui(lang, "eval_select"),
        lang=lang,
    )
    if result is None:
        raise typer.Exit(code=1)
    content, source_display = result

    llm = LLMHandler(mode=settings.default_mode, skill="evaluator", lang=lang)

    title = ui(lang, "eval_title")
    typer.echo("")
    typer.echo(typer.style(f"  {title}", fg=typer.colors.RED, bold=True))
    typer.echo(f"  {'-' * len(title)}")
    _echo_wrapped_detail(ui(lang, "source_label"), source_display)
    typer.echo(f"  {ui(lang, 'eval_exit_hint')}\n")

    messages = [{"role": "user", "content": llm.build_initial_message(content)}]

    typer.echo(f"  {ui(lang, 'thinking_examiner_first')}...")
    try:
        response = llm.chat(messages)
        messages.append({"role": "assistant", "content": response})
        typer.echo(
            f"\n{typer.style(ui(lang, 'examiner_label'), fg=typer.colors.RED, bold=True)}\n{response}\n"
        )
    except Exception as exc:
        logger.error(f"Failed to start evaluation: {exc}")
        return

    exit_words = {"exit", "quit", "bye", "fin"}
    if lang == "es":
        exit_words.add("salir")
    examiner_label = ui(lang, "examiner_label")
    your_answer = ui(lang, "your_answer")

    while True:
        try:
            user_input = typer.prompt(f"  {your_answer}")

            if not user_input.strip():
                continue

            if user_input.lower() in exit_words:
                messages.append({"role": "user", "content": user_input})
                typer.echo(f"  {ui(lang, 'thinking_examiner_score')}...")
                response = llm.chat(messages)
                typer.echo(
                    f"\n{typer.style(ui(lang, 'final_report'), fg=typer.colors.RED, bold=True)}\n{response}\n"
                )
                break

            messages.append({"role": "user", "content": user_input})

            typer.echo(f"  {ui(lang, 'thinking_examiner_judge')}...")
            response = llm.chat(messages)
            messages.append({"role": "assistant", "content": response})
            typer.echo(
                f"\n{typer.style(examiner_label, fg=typer.colors.RED, bold=True)}\n{response}\n"
            )

        except KeyboardInterrupt:
            typer.echo(
                f"\n  {typer.style(ui(lang, 'session_aborted'), fg=typer.colors.YELLOW, bold=True)}\n"
            )
            break
        except Exception as exc:
            logger.error(f"Error during evaluation: {exc}")
            break
