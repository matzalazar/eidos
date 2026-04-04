import os
from pathlib import Path
from typing import Annotated

import ollama
import typer
from dotenv import set_key
from loguru import logger

from eidos.cli import _prompt_path, _resolve_env_path
from eidos.config import Settings, load_settings
from eidos.logger import configure_logging

models_app: typer.Typer = typer.Typer(
    name="models",
    help="Configure backends, models, and runtime settings.",
    invoke_without_command=True,
)


@models_app.callback()
def models_callback(ctx: typer.Context) -> None:
    """Configure backends, models, and runtime settings."""
    if ctx.invoked_subcommand is not None:
        return
    configure_logging()
    _interactive_config_menu()


def _interactive_config_menu() -> None:
    """Interactive menu for eidos configuration."""
    settings = load_settings()
    while True:
        typer.echo("")
        typer.echo(typer.style("  eidos — Configuration Menu", fg=typer.colors.CYAN, bold=True))
        typer.echo("  " + "-" * 26)

        typer.echo(f"  [1] Default Mode    : {settings.default_mode}")
        typer.echo(f"  [2] Default Lang    : {settings.default_lang}")
        typer.echo(f"  [3] Local Model     : {settings.ollama_model}")
        typer.echo(f"  [4] Cloud Model     : {settings.openrouter_model}")
        typer.echo(f"  [5] Target Path     : {settings.target_path}")
        typer.echo("  [0] Exit")
        typer.echo("")

        choice = typer.prompt("  Select an option", default="0")

        if choice == "0":
            typer.echo("  Configuration finished.")
            break
        elif choice == "1":
            settings = _set_default_mode(settings)
        elif choice == "2":
            settings = _set_default_lang(settings)
        elif choice == "3":
            settings = _set_local_model(settings)
        elif choice == "4":
            settings = _set_router_model(settings)
        elif choice == "5":
            settings = _set_target_path(settings)
        else:
            logger.warning(f"Invalid choice: {choice}")


def _update_env(settings: Settings, key: str, value: str) -> Settings:
    """Write to .env, update os.environ, and return a mutated settings instance."""
    env_path = _resolve_env_path()
    env_path.touch(exist_ok=True)
    set_key(str(env_path), key.upper(), value)
    os.environ[key.upper()] = value
    logger.success(f"Updated {key} → {value}")
    # Mutate in-memory so the menu reflects the new value immediately
    field = key.lower()
    new_val: str | Path = Path(value) if field.endswith("_path") else value
    object.__setattr__(settings, field, new_val)
    return settings


def _set_default_mode(settings: Settings) -> Settings:
    mode = typer.prompt("  Select Default Mode [local/cloud]", default=settings.default_mode)
    if mode not in ("local", "cloud"):
        logger.warning(f"Invalid mode: {mode}. Must be 'local' or 'cloud'.")
        return settings
    return _update_env(settings, "DEFAULT_MODE", mode)


def _set_default_lang(settings: Settings) -> Settings:
    lang = typer.prompt("  Select Default Language [es/en]", default=settings.default_lang)
    if lang not in ("es", "en"):
        logger.warning(f"Invalid language: {lang}. Must be 'es' or 'en'.")
        return settings
    return _update_env(settings, "DEFAULT_LANG", lang)


def _set_local_model(settings: Settings) -> Settings:
    try:
        client = ollama.Client(host=settings.ollama_base_url)
        resp = client.list()
        models_list = [m.model for m in resp.models]
        if not models_list:
            logger.warning("No local models found in Ollama.")
            new_model = typer.prompt(
                "  Enter Ollama model name manually", default=settings.ollama_model
            )
        else:
            typer.echo("\n  Available Ollama Models:")
            for i, name in enumerate(models_list, 1):
                typer.echo(f"    [{i}] {name}")

            idx = typer.prompt("\n  Select a model", default="1")
            try:
                idx_int = int(idx)
            except ValueError:
                logger.warning("Invalid selection.")
                return settings
            if 1 <= idx_int <= len(models_list):
                new_model = models_list[idx_int - 1]
            else:
                logger.warning("Invalid selection.")
                return settings
    except Exception as e:
        logger.error(f"Could not connect to Ollama: {e}")
        new_model = typer.prompt(
            "  Enter Ollama model name manually", default=settings.ollama_model
        )

    return _update_env(settings, "OLLAMA_MODEL", new_model)


def _set_router_model(settings: Settings) -> Settings:
    presets = [
        "openai/gpt-4o-mini",
        "openai/gpt-4o",
        "anthropic/claude-3.5-haiku",
        "anthropic/claude-sonnet-4-5",
        "google/gemini-2.0-flash-001",
        "meta-llama/llama-3.3-70b-instruct",
        "mistralai/mistral-small-3.1-24b-instruct",
    ]
    typer.echo("\n  OpenRouter Presets:")
    for i, name in enumerate(presets, 1):
        typer.echo(f"    [{i}] {name}")
    typer.echo("    [0] Custom")

    idx = typer.prompt("\n  Select a model", default="1")
    try:
        idx_int = int(idx)
    except ValueError:
        logger.warning("Invalid selection.")
        return settings

    if idx_int == 0:
        new_model = typer.prompt("  Enter OpenRouter model ID", default=settings.openrouter_model)
    elif 1 <= idx_int <= len(presets):
        new_model = presets[idx_int - 1]
    else:
        logger.warning("Invalid selection.")
        return settings

    return _update_env(settings, "OPENROUTER_MODEL", new_model)


def _set_target_path(settings: Settings) -> Settings:
    path = _prompt_path("  Enter Target Path", default=str(settings.target_path))
    return _update_env(settings, "TARGET_PATH", str(path))


@models_app.command("list")
def list_models(
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """List available local models via Ollama."""
    configure_logging(verbose)
    try:
        settings = load_settings()
        client = ollama.Client(host=settings.ollama_base_url)
        resp = client.list()
        models_list = resp.models
        if not models_list:
            logger.warning("No local models found in Ollama.")
            return

        typer.echo("")
        typer.echo(typer.style("  Ollama Models", fg=typer.colors.CYAN, bold=True))
        typer.echo("  " + "-" * 13)
        for m in models_list:
            typer.echo(f"  - {m.model}")
        typer.echo("")
    except Exception as e:
        logger.error(f"Could not connect to Ollama: {e}")
        raise typer.Exit(code=1) from e
