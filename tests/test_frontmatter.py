from pathlib import Path

from eidos.frontmatter import build, read


def test_build_frontmatter():
    result = build(
        title="Test Title",
        source="doc.pdf",
        tags=["a", "b", "c"],
        skill="academic",
        model="llama3",
        mode="local",
        pages=10,
        lang="en",
    )
    assert "title: Test Title" in result
    assert "source: doc.pdf" in result
    assert "- a\n- b\n- c" in result
    assert "pages: 10" in result
    assert result.startswith("---")
    assert result.endswith("---\n\n")


def test_read_frontmatter(tmp_path: Path):
    doc = tmp_path / "doc.md"
    doc.write_text("---\ntitle: abc\npages: 5\n---\nbody")
    meta = read(doc)
    assert meta["title"] == "abc"
    assert meta["pages"] == 5


def test_read_empty_frontmatter(tmp_path: Path):
    doc = tmp_path / "doc.md"
    doc.write_text("just body")
    meta = read(doc)
    assert meta == {}


def test_read_invalid_path():
    meta = read(Path("/does/not/exist.md"))
    assert meta == {}
