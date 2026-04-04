from pathlib import Path
from typing import Annotated, Optional

import typer
from loguru import logger

import eidos.frontmatter as fm
from eidos.cli import _echo_wrapped_detail, _prompt_path
from eidos.config import SUPPORTED_MODES, load_settings
from eidos.llm_handler import LLMHandler
from eidos.logger import configure_logging
from eidos.pdf_processor import PDFProcessor
from eidos.sanitizer import sanitize
from eidos.skills import catalog
from eidos.tree_builder import walk

_LONG_PDF_PAGE_THRESHOLD = 40
_LONG_TEXT_CHAR_THRESHOLD = 120_000


def summarize(
    source: Annotated[
        Optional[Path], typer.Argument(help="PDF file or folder to summarize.")
    ] = None,
    target: Annotated[
        Optional[Path],
        typer.Option("--target", "-t", help="Output directory. Defaults to TARGET_PATH in .env."),
    ] = None,
    mode: Annotated[
        Optional[str],
        typer.Option("--mode", "-m", help="LLM backend: local (Ollama) or cloud (OpenRouter)."),
    ] = None,
    skill: Annotated[
        Optional[str],
        typer.Option(
            "--skill",
            "-s",
            metavar="SKILL",
            help=f"Prompting strategy. Default: {catalog.DEFAULT}. See: eidos skills list",
        ),
    ] = None,
    tags: Annotated[
        str,
        typer.Option(
            "--tags",
            "-g",
            metavar="TAG[,TAG...]",
            help="Comma-separated tags embedded in the YAML frontmatter.",
        ),
    ] = "",
    chunk_pages: Annotated[
        int,
        typer.Option(
            "--chunk-pages",
            metavar="N",
            help="Split long PDFs into N-page chunks and combine results (map-reduce).",
        ),
    ] = 0,
    reduce_max_chars: Annotated[
        int,
        typer.Option(
            "--reduce-max-chars",
            metavar="N",
            help="Approximate character budget per combine step when chunking (lower helps local models).",
        ),
    ] = 12_000,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Re-process files that were already summarized.")
    ] = False,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Show what would be processed without writing any files."),
    ] = False,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable debug logging")] = False,
) -> None:
    """Summarize PDF files into structured Markdown."""
    configure_logging(verbose)
    settings = load_settings()

    # 1. Interactive Path Selection
    if source is None:
        typer.echo("")
        typer.echo(typer.style("  Summarization Setup", fg=typer.colors.CYAN, bold=True))
        typer.echo("  " + "-" * 19)
        source = _prompt_path("  Enter Source (PDF or folder)", default=str(settings.source_path))

    if not source.exists():
        logger.error(f"Source path does not exist: {source}")
        raise typer.Exit(code=1)

    if target is None:
        target = _prompt_path("  Enter Target folder", default=str(settings.target_path))

    target_path = target
    llm_mode = mode or settings.default_mode
    skill_name = skill or catalog.DEFAULT
    lang = settings.default_lang
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]

    if chunk_pages < 0:
        logger.error("--chunk-pages must be >= 0")
        raise typer.Exit(code=1)
    if reduce_max_chars < 1:
        logger.error("--reduce-max-chars must be >= 1")
        raise typer.Exit(code=1)

    if llm_mode not in SUPPORTED_MODES:
        logger.error(f"Invalid mode: {llm_mode!r}. Supported modes: {', '.join(SUPPORTED_MODES)}")
        raise typer.Exit(code=1)

    logger.info(f"Source: {source}")
    logger.info(f"Backend: {llm_mode} (skill: {skill_name}, lang: {lang})")

    # Validate skill name
    try:
        catalog.get(skill_name)
    except ValueError as exc:
        logger.error(f"Invalid skill: {exc}")
        raise typer.Exit(code=1) from exc

    # 2. Discover files
    if source.is_file():
        if source.suffix.lower() != ".pdf":
            logger.error("SOURCE must be a .pdf file or a directory.")
            raise typer.Exit(code=1)
        target_path.mkdir(parents=True, exist_ok=True)
        dst = target_path / (sanitize(source.stem) + ".md")
        entries = [(source, dst, "pending" if force or not dst.exists() else "done")]
        source_root = source.parent
    else:
        entries = list(walk(source, target_path, force=force))
        source_root = source

    pending = [(s, d) for s, d, st in entries if st == "pending"]
    done_count = sum(1 for *_, st in entries if st == "done")

    if not pending:
        logger.info("Nothing to do. All files already processed.")
        return

    # 3. Preview
    typer.echo("")
    typer.echo(typer.style("  Summary of action", fg=typer.colors.CYAN, bold=True))
    typer.echo("  " + "-" * 17)
    _echo_wrapped_detail("Source", str(source))
    _echo_wrapped_detail("Target", str(target_path))
    _echo_wrapped_detail("Mode", llm_mode)
    _echo_wrapped_detail("Skill", skill_name)
    if chunk_pages:
        _echo_wrapped_detail("Chunk pages", str(chunk_pages))

    typer.echo(f"\n  Files to process : {len(pending)}")
    if done_count:
        typer.echo(f"  Already done     : {done_count}")
    typer.echo("")

    if dry_run:
        logger.info("Dry run enabled. No files will be processed.")
        return

    if not typer.confirm("  Proceed?", default=True):
        typer.echo("\nAborted.")
        return

    typer.echo("")

    # 4. Initialise LLM
    try:
        llm = LLMHandler(mode=llm_mode, skill=skill_name, lang=lang)
    except (ValueError, RuntimeError) as exc:
        logger.error(f"LLM Initialization failed: {exc}")
        raise typer.Exit(code=1) from exc

    # 5. Process
    ok, errors = 0, 0
    for src_file, dst_file in pending:
        name = src_file.name
        short = name[:50] + ("..." if len(name) > 50 else "")
        logger.info(f"Processing {short}")

        try:
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            pages = 0
            if chunk_pages:
                pages_result = PDFProcessor.extract_pages(src_file)
                pages = pages_result.pages

                chunk_summaries: list[str] = []
                total_chunks = max(1, (pages + chunk_pages - 1) // chunk_pages)
                for idx, start in enumerate(range(0, pages, chunk_pages), start=1):
                    end = min(start + chunk_pages, pages)
                    chunk_text = "\n".join(pages_result.page_texts[start:end]).strip()
                    if not chunk_text:
                        logger.warning(
                            f"Chunk {idx}/{total_chunks} (pages {start + 1}-{end}) empty."
                        )
                        continue
                    logger.info(f"Summarizing chunk {idx}/{total_chunks} (pages {start + 1}-{end})")
                    chunk_summaries.append(llm.summarize(chunk_text))

                logger.info(f"Combining {len(chunk_summaries)} chunk summaries…")
                summary = llm.combine_summaries(chunk_summaries, max_chars=reduce_max_chars)
            else:
                result = PDFProcessor.extract(src_file)
                pages = result.pages
                if (
                    pages >= _LONG_PDF_PAGE_THRESHOLD
                    or len(result.text) >= _LONG_TEXT_CHAR_THRESHOLD
                ):
                    suggested = 5 if llm_mode == "local" else 10
                    logger.warning(
                        "Large PDF detected "
                        f"({pages} pages, ~{len(result.text):,} chars). "
                        f"Consider: --chunk-pages {suggested} "
                        "(and optionally lower --reduce-max-chars for local models)."
                    )
                summary = llm.summarize(result.text)

            if not tag_list:
                logger.info("Extracting tags…")
            final_tags = tag_list or llm.extract_tags(summary)

            try:
                rel_source = str(src_file.relative_to(source_root))
            except ValueError:
                rel_source = src_file.name

            front = fm.build(
                title=src_file.stem.replace("_", " "),
                source=rel_source,
                tags=final_tags,
                skill=llm.skill_name,
                model=llm.model_name,
                mode=llm_mode,
                lang=llm.lang,
                pages=pages,
            )

            dst_file.write_text(front + summary, encoding="utf-8")
            logger.success(f"Summarized: {src_file.name} -> {dst_file.name}")
            ok += 1
        except Exception as exc:
            logger.error(f"Error processing {src_file.name}: {exc}")
            errors += 1

    if errors:
        logger.warning(f"Completed with {errors} errors. {ok} files summarized.")
    else:
        logger.success(f"Done! {ok} files summarized successfully.")
