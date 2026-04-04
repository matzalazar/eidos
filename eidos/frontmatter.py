"""
Build and read YAML frontmatter blocks embedded in summary markdown files.

Schema::

    ---
    title: Document Title
    source: relative/path/to/original.pdf
    created: 2026-03-28T15:30:00
    tags:
      - study
      - physics
    skill: academic
    model: openai/gpt-4o-mini
    mode: cloud
    lang: en
    pages: 42
    ---
"""

from datetime import datetime
from pathlib import Path
from typing import Any

import yaml


def build(
    *,
    title: str,
    source: str,
    tags: list[str],
    skill: str,
    model: str,
    mode: str,
    pages: int,
    lang: str = "en",
) -> str:
    """Return a YAML frontmatter block (including the surrounding --- delimiters)."""
    data = {
        "title": title,
        "source": source,
        "created": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "tags": sorted(set(tags)),
        "skill": skill,
        "model": model,
        "mode": mode,
        "lang": lang,
        "pages": pages,
    }
    return f"---\n{yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False)}---\n\n"


def read(path: Path) -> dict[str, Any]:
    """Parse the YAML frontmatter from a markdown file.

    Returns an empty dict if the file has no frontmatter or it cannot be parsed.
    """
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return {}

    if not content.startswith("---"):
        return {}

    lines = content.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}

    end_index = None
    for idx, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_index = idx
            break

    if end_index is None:
        return {}

    yaml_block = "".join(lines[1:end_index])

    try:
        return yaml.safe_load(yaml_block) or {}
    except yaml.YAMLError:
        return {}
