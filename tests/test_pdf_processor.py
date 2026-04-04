from unittest.mock import MagicMock, patch

import pytest

from eidos.pdf_processor import PDFPagesResult, PDFProcessor, PDFResult


def _make_reader(page_texts: list[str]) -> MagicMock:
    pages = []
    for text in page_texts:
        page = MagicMock()
        page.extract_text.return_value = text
        pages.append(page)
    reader = MagicMock()
    reader.pages = pages
    return reader


def test_extract_returns_pdf_result(tmp_path):
    reader = _make_reader(["Page one content"])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract(tmp_path / "test.pdf")
    assert isinstance(result, PDFResult)


def test_extract_page_count(tmp_path):
    reader = _make_reader(["Page 1", "Page 2", "Page 3"])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract(tmp_path / "test.pdf")
    assert result.pages == 3


def test_extract_joins_pages_with_newlines(tmp_path):
    reader = _make_reader(["First page", "Second page"])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract(tmp_path / "test.pdf")
    assert "First page" in result.text
    assert "Second page" in result.text


def test_extract_handles_none_page_text(tmp_path):
    reader = _make_reader([None, "Real content", None])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract(tmp_path / "test.pdf")
    assert "Real content" in result.text
    assert result.pages == 3


def test_extract_raises_runtime_error_on_failure(tmp_path):
    with patch("eidos.pdf_processor.PdfReader", side_effect=Exception("corrupt file")):
        with pytest.raises(RuntimeError, match="Could not read"):
            PDFProcessor.extract(tmp_path / "broken.pdf")


def test_extract_error_message_includes_filename(tmp_path):
    pdf = tmp_path / "my_document.pdf"
    with patch("eidos.pdf_processor.PdfReader", side_effect=Exception("oops")):
        with pytest.raises(RuntimeError, match="my_document.pdf"):
            PDFProcessor.extract(pdf)


def test_extract_pages_returns_pdf_pages_result(tmp_path):
    reader = _make_reader(["Page 1", "Page 2"])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract_pages(tmp_path / "test.pdf")
    assert isinstance(result, PDFPagesResult)


def test_extract_pages_page_count(tmp_path):
    reader = _make_reader(["Page 1", "Page 2", "Page 3"])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract_pages(tmp_path / "test.pdf")
    assert result.pages == 3


def test_extract_pages_handles_none_page_text(tmp_path):
    reader = _make_reader([None, "Real content", None])
    with patch("eidos.pdf_processor.PdfReader", return_value=reader):
        result = PDFProcessor.extract_pages(tmp_path / "test.pdf")
    assert result.page_texts == ["", "Real content", ""]
    assert result.pages == 3


def test_extract_pages_error_message_includes_filename(tmp_path):
    pdf = tmp_path / "my_document.pdf"
    with patch("eidos.pdf_processor.PdfReader", side_effect=Exception("oops")):
        with pytest.raises(RuntimeError, match="my_document.pdf"):
            PDFProcessor.extract_pages(pdf)
