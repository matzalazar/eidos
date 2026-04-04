from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader


@dataclass
class PDFResult:
    text: str
    pages: int


@dataclass
class PDFPagesResult:
    page_texts: list[str]
    pages: int


class PDFProcessor:
    @staticmethod
    def extract(file_path: Path) -> PDFResult:
        """Extract text and page count from a PDF file.

        Raises:
            RuntimeError: If the file cannot be opened or read.
        """
        try:
            reader = PdfReader(file_path)
            pages = len(reader.pages)
            text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
            return PDFResult(text=text, pages=pages)
        except Exception as e:
            raise RuntimeError(f"Could not read '{file_path.name}': {e}") from e

    @staticmethod
    def extract_pages(file_path: Path) -> PDFPagesResult:
        """Extract per-page text from a PDF file.

        This is useful for chunked summarization (map-reduce) on long PDFs.

        Raises:
            RuntimeError: If the file cannot be opened or read.
        """
        try:
            reader = PdfReader(file_path)
            page_texts = [page.extract_text() or "" for page in reader.pages]
            pages = len(page_texts)
            return PDFPagesResult(page_texts=page_texts, pages=pages)
        except Exception as e:
            raise RuntimeError(f"Could not read '{file_path.name}': {e}") from e
