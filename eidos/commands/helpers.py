from pathlib import Path

import typer
from loguru import logger

from eidos.cli import _prompt_path
from eidos.config import load_settings
from eidos.skills.base import ui


def _load_session_content(
    source: Path | None,
    setup_title: str,
    dir_title: str,
    all_label: str,
    select_prompt: str,
    *,
    lang: str = "en",
    add_file_headers: bool = False,
) -> tuple[str, str] | None:
    """Prompt for source if needed, load .md content with frontmatter stripped.

    Returns (content, display_name) or None on error/abort.
    """
    settings = load_settings()

    if source is None:
        sep = "-" * len(setup_title)
        typer.echo("")
        typer.echo(typer.style(f"  {setup_title}", fg=typer.colors.CYAN, bold=True))
        typer.echo(f"  {sep}")
        source = _prompt_path(
            f"  {ui(lang, 'enter_summary_file')}", default=str(settings.target_path)
        )

    if not source.exists():
        logger.error(f"Path not found: {source}")
        return None

    if source.is_dir():
        md_files = sorted(source.rglob("*.md"))
        if not md_files:
            logger.warning(f"No summary files (.md) found in {source}")
            return None

        sep = "-" * len(dir_title)
        typer.echo("")
        typer.echo(typer.style(f"  {dir_title}", fg=typer.colors.CYAN, bold=True))
        typer.echo(f"  {sep}")
        typer.echo(f"  [0] {all_label} ({len(md_files)} {ui(lang, 'files_unit')})")
        for i, f in enumerate(md_files, 1):
            try:
                rel_str = str(f.relative_to(source))
            except ValueError:
                rel_str = f.name
            typer.echo(f"  [{i}] {rel_str}")

        typer.echo("")
        idx_raw = typer.prompt(f"  {select_prompt}", default="0")
        try:
            idx = int(idx_raw)
        except ValueError:
            logger.error("Invalid selection.")
            return None

        if idx == 0:
            all_content = []
            for f in md_files:
                f_content = f.read_text(encoding="utf-8")
                if f_content.startswith("---"):
                    parts = f_content.split("---", 2)
                    if len(parts) >= 3:
                        f_content = parts[2].strip()
                if add_file_headers:
                    all_content.append(f"--- File: {f.name} ---\n{f_content}")
                else:
                    all_content.append(f_content)
            return "\n\n".join(all_content), f"{ui(lang, 'all_files_label')} {source.name}"
        elif 1 <= idx <= len(md_files):
            source = md_files[idx - 1]
        else:
            logger.error("Invalid selection.")
            return None

    try:
        raw = source.read_text(encoding="utf-8")
        if raw.startswith("---"):
            parts = raw.split("---", 2)
            if len(parts) >= 3:
                raw = parts[2].strip()
        return raw, source.name
    except Exception as exc:
        logger.error(f"Failed to read file: {exc}")
        return None
