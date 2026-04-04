import typer

from eidos.logger import configure_logging
from eidos.skills import catalog

skills_app: typer.Typer = typer.Typer(
    name="skills",
    help="List and manage prompting strategies.",
)


@skills_app.callback()
def skills_callback() -> None:
    """List and manage prompting strategies."""


@skills_app.command("list")
def list_skills(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging"),
) -> None:
    """List all available summarization skills."""
    configure_logging(verbose)

    typer.echo("")
    typer.echo(typer.style("  Available Summarization Skills", fg=typer.colors.CYAN, bold=True))
    typer.echo("  " + "-" * 30)

    col_name = 18
    col_desc = 55
    typer.echo(typer.style(f"  {'Skill':<{col_name}} {'Description'}", bold=True))
    typer.echo("  " + "─" * (col_name + col_desc))

    for s in catalog.CATALOG.values():
        if s.name in catalog.SESSION_SKILLS:
            continue
        name = s.name
        if s.name == catalog.DEFAULT:
            name += " (default)"
        typer.echo(f"  {name:<{col_name}} {s.description}")

    typer.echo("\n  Use with: eidos summarize <src> --skill NAME")
    typer.echo(
        "  Session skills are used automatically by their commands (study, evaluate-me, export).\n"
    )
