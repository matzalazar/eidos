from pathlib import Path

from eidos.tree_builder import walk


def test_walk_discovers_pdfs(tmp_path: Path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()

    # Create dummy pdf
    (source / "doc.pdf").write_text("dummy")
    # Create non-pdf
    (source / "doc.txt").write_text("text")

    entries = list(walk(source, target))

    # only one PDF should be yielded
    assert len(entries) == 1
    src, dst, status = entries[0]

    assert src == source / "doc.pdf"
    assert dst.name == "doc.md"
    assert status == "pending"


def test_walk_marks_existing_as_done(tmp_path: Path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()

    (source / "doc.pdf").write_text("dummy")
    (target / "doc.md").write_text("done")

    entries = list(walk(source, target))

    assert len(entries) == 1
    _, _, status = entries[0]
    assert status == "done"


def test_walk_force_overrides_done(tmp_path: Path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()

    (source / "doc.pdf").write_text("dummy")
    (target / "doc.md").write_text("done")

    entries = list(walk(source, target, force=True))

    assert len(entries) == 1
    _, _, status = entries[0]
    assert status == "pending"


def test_walk_nested_directories(tmp_path: Path):
    source = tmp_path / "source"
    target = tmp_path / "target"

    nested = source / "My Folder"
    nested.mkdir(parents=True)
    (nested / "Paper 1.pdf").write_text("dummy")

    entries = list(walk(source, target))

    assert len(entries) == 1
    src, dst, _ = entries[0]

    # Check that dir name and file name are sanitized
    assert dst == target / "My_Folder" / "Paper_1.md"
