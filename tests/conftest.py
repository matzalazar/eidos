from pathlib import Path

import pytest

from eidos.frontmatter import build


@pytest.fixture
def sample_md(tmp_path) -> Path:
    """A .md file with valid YAML frontmatter and body content."""
    md = tmp_path / "sample.md"
    block = build(
        title="Sample Document",
        source="sample.pdf",
        tags=["test", "study"],
        skill="academic",
        model="llama3",
        mode="local",
        pages=10,
    )
    md.write_text(block + "## Overview\n\nSome study content here.\n")
    return md


@pytest.fixture
def pdf_tree(tmp_path) -> tuple[Path, Path]:
    """A source directory with nested PDFs and a target directory."""
    source = tmp_path / "source"
    target = tmp_path / "target"

    (source / "physics").mkdir(parents=True)
    (source / "math").mkdir(parents=True)

    (source / "intro.pdf").write_bytes(b"fake pdf")
    (source / "physics" / "thermo.pdf").write_bytes(b"fake pdf")
    (source / "math" / "calculus.pdf").write_bytes(b"fake pdf")

    return source, target
