import typer

from eidos.cli import _echo_wrapped_detail
from eidos.config import load_settings
from eidos.logger import configure_logging
from eidos.skills import catalog


def show_config() -> None:
    """Show the current runtime configuration."""
    configure_logging()

    settings = load_settings()

    typer.echo("")
    typer.echo(typer.style("  Configuration", fg=typer.colors.CYAN, bold=True))
    typer.echo("  " + "-" * 13)
    _echo_wrapped_detail("Default mode", settings.default_mode)
    _echo_wrapped_detail("Default lang", settings.default_lang)
    _echo_wrapped_detail("Local model", settings.ollama_model)
    _echo_wrapped_detail("Cloud model", settings.openrouter_model)
    _echo_wrapped_detail("Cloud max tokens", str(settings.openrouter_max_tokens))
    _echo_wrapped_detail(
        "OpenRouter API",
        "Configured" if settings.openrouter_api_key else "Missing",
    )
    _echo_wrapped_detail("Target path", str(settings.target_path))
    _echo_wrapped_detail("Default skill", catalog.DEFAULT)
    typer.echo("")
