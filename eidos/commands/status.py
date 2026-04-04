from pathlib import Path
from typing import Annotated, Optional

import typer

import eidos.frontmatter as fm
from eidos.config import load_settings
from eidos.logger import configure_logging


def status(
    target: Annotated[Optional[Path], typer.Argument(help="Target directory to inspect.")] = None,
    tag: Annotated[Optional[str], typer.Option("--tag", "-g", help="Filter by tag.")] = None,
    skill: Annotated[Optional[str], typer.Option("--skill", "-s", help="Filter by skill.")] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """Show a metadata table for all summaries in TARGET."""
    configure_logging(verbose)

    settings = load_settings()
    target_path = target or settings.target_path

    if not target_path.exists():
        typer.echo(f"\n  Target directory not found: {target_path}")
        typer.echo("  Hint: Run 'eidos summarize <source>' first to generate summaries.")
        typer.echo("  Or use 'eidos status /path/to/summaries' to check a specific folder.\n")
        return

    md_files = sorted(target_path.rglob("*.md"))
    if not md_files:
        typer.echo(f"\n  No summary files (.md) found in: {target_path}")
        typer.echo("  Hint: If you have PDFs elsewhere, try 'eidos status <path>'\n")
        return

    typer.echo("")
    typer.echo(typer.style("  Vault Status Summary", fg=typer.colors.CYAN, bold=True))
    typer.echo("  " + "-" * 20)

    col_file = 35
    col_skill = 12
    col_model = 22
    col_tags = 20
    header = (
        f"  {'File':<{col_file}} {'Skill':<{col_skill}} {'Model':<{col_model}}"
        f" {'Tags':<{col_tags}} {'Pgs':>4}"
    )
    typer.echo(typer.style(header, bold=True))
    typer.echo("  " + "─" * (col_file + col_skill + col_model + col_tags + 6))

    shown = 0
    for md in md_files:
        meta = fm.read(md)
        file_tags = meta.get("tags") or []
        file_skill = meta.get("skill") or ""

        if tag and tag not in file_tags:
            continue
        if skill and file_skill != skill:
            continue

        try:
            rel = str(md.relative_to(target_path))
        except ValueError:
            rel = md.name

        tags_str = ", ".join(file_tags) if file_tags else "-"
        pages_str = str(meta.get("pages") or "-")
        model_str = meta.get("model") or "-"

        # Truncate long values to keep columns aligned
        rel_d = rel[: col_file - 1] + "…" if len(rel) > col_file else rel
        model_d = model_str[: col_model - 1] + "…" if len(model_str) > col_model else model_str
        tags_d = tags_str[: col_tags - 1] + "…" if len(tags_str) > col_tags else tags_str

        typer.echo(
            f"  {rel_d:<{col_file}} {file_skill or '-':<{col_skill}}"
            f" {model_d:<{col_model}} {tags_d:<{col_tags}} {pages_str:>4}"
        )
        shown += 1

    if shown == 0:
        typer.echo(f"  No files match your filters (tag={tag or 'any'}, skill={skill or 'any'}).")

    typer.echo(f"\n  Showing {shown} of {len(md_files)} files in {target_path}\n")
