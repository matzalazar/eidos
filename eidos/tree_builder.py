import os
from pathlib import Path
from typing import Generator

from eidos.sanitizer import sanitize

# (source_file, target_file, status)  —  status: "pending" | "done"
FileEntry = tuple[Path, Path, str]


def walk(
    source: Path,
    target: Path,
    *,
    force: bool = False,
) -> Generator[FileEntry, None, None]:
    """Enumerate all PDFs under source and map them to sanitized target paths.

    Yields ``(src_file, dst_file, status)`` for every PDF found:

    - ``src_file``  — original PDF path
    - ``dst_file``  — corresponding ``.md`` path under target (sanitized name)
    - ``status``    — ``"pending"`` if the file should be processed,
                      ``"done"`` if it already exists and *force* is False

    This is a pure enumerator — it does not create directories or write files.
    """
    for root, dirs, files in os.walk(source):
        dirs.sort()
        rel = Path(root).relative_to(source)

        sanitized_parts = [sanitize(part) for part in rel.parts]
        target_dir = target.joinpath(*sanitized_parts) if sanitized_parts else target

        for filename in sorted(files):
            if not filename.lower().endswith(".pdf"):
                continue

            src_file = Path(root) / filename
            dst_file = target_dir / (sanitize(Path(filename).stem) + ".md")
            status = "pending" if force or not dst_file.exists() else "done"
            yield src_file, dst_file, status
