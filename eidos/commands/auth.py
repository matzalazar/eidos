from typing import Annotated

import typer
from dotenv import set_key
from loguru import logger

from eidos.cli import _resolve_env_path
from eidos.config import load_settings
from eidos.logger import configure_logging


def auth(
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """Save the OpenRouter API key to .env."""
    configure_logging(verbose)
    _configure_openrouter()


def _configure_openrouter() -> None:
    typer.echo("")
    typer.echo(typer.style("  OpenRouter Authentication", fg=typer.colors.CYAN, bold=True))
    typer.echo("  " + "-" * 25)

    settings = load_settings()
    existing_key = settings.openrouter_api_key
    if existing_key:
        masked = existing_key[:4] + "*" * (len(existing_key) - 8) + existing_key[-4:]
        typer.echo(f"  Existing API key found: {typer.style(masked, fg=typer.colors.YELLOW)}")
        if not typer.confirm("  Do you want to replace it?", default=False):
            typer.echo("\n  Configuration unchanged.")
            return
        typer.echo("")

    typer.echo("  Get an API key at: https://openrouter.ai/keys\n")

    api_key = typer.prompt("  Enter New OpenRouter API Key", hide_input=True)
    if not api_key.strip():
        logger.warning("Aborted. API key cannot be empty.")
        return

    env_path = _resolve_env_path()
    env_path.touch(exist_ok=True)
    set_key(str(env_path), "OPENROUTER_API_KEY", api_key.strip())
    logger.success("API key saved to .env")
