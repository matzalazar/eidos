from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from eidos.cli import app
from eidos.frontmatter import build


@pytest.fixture
def runner():
    return CliRunner(env={"COLUMNS": "300"})


# ── global help ───────────────────────────────────────────────────────────────


def test_root_help(runner):
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "eidos" in result.output


def test_root_lists_commands(runner):
    result = runner.invoke(app, ["--help"])
    for cmd in ("summarize", "status", "study", "quiz", "skills", "models"):
        assert cmd in result.output


# ── skills ────────────────────────────────────────────────────────────────────


def test_skills_list_exit_code(runner):
    result = runner.invoke(app, ["skills", "list"])
    assert result.exit_code == 0


def test_skills_list_shows_summarization_skills(runner):
    result = runner.invoke(app, ["skills", "list"])
    for skill in ("academic", "technical", "legal", "concise"):
        assert skill in result.output
    # Session skills should not appear in the summarization list
    for skill in ("tutor", "evaluator", "anki"):
        assert skill not in result.output


def test_skills_list_marks_default(runner):
    result = runner.invoke(app, ["skills", "list"])
    assert "default" in result.output


# ── config ────────────────────────────────────────────────────────────────────


def test_config_exit_code(runner):
    result = runner.invoke(app, ["config"])
    assert result.exit_code == 0


# ── status ────────────────────────────────────────────────────────────────────


def test_status_empty_directory(runner, tmp_path):
    result = runner.invoke(app, ["status", str(tmp_path)])
    assert result.exit_code == 0
    assert "No summary files" in result.output


def test_status_shows_md_file(runner, tmp_path):
    md = tmp_path / "doc.md"
    block = build(
        title="My Paper",
        source="doc.pdf",
        tags=["exam"],
        skill="academic",
        model="llama3",
        mode="local",
        pages=5,
    )
    md.write_text(block + "Content")

    result = runner.invoke(app, ["status", str(tmp_path)])
    assert result.exit_code == 0
    assert "doc.md" in result.output


def test_status_filter_by_tag(runner, tmp_path):
    md_a = tmp_path / "a.md"
    md_b = tmp_path / "b.md"

    block_a = build(
        title="A",
        source="a.pdf",
        tags=["physics"],
        skill="academic",
        model="llama3",
        mode="local",
        pages=1,
    )
    block_b = build(
        title="B",
        source="b.pdf",
        tags=["math"],
        skill="academic",
        model="llama3",
        mode="local",
        pages=1,
    )
    md_a.write_text(block_a + "content")
    md_b.write_text(block_b + "content")

    result = runner.invoke(app, ["status", str(tmp_path), "--tag", "physics"])
    assert "a.md" in result.output
    assert "b.md" not in result.output


# ── summarize ─────────────────────────────────────────────────────────────────


def test_summarize_rejects_unknown_skill(runner, tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"fake")
    target = tmp_path / "out"
    result = runner.invoke(
        app, ["summarize", str(pdf), "--target", str(target), "--skill", "unknown_skill"]
    )
    assert result.exit_code != 0
    assert "Unknown skill" in result.output


def test_summarize_dry_run_writes_nothing(runner, tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    (source / "doc.pdf").write_bytes(b"fake")

    result = runner.invoke(app, ["summarize", str(source), "--target", str(target), "--dry-run"])
    assert result.exit_code == 0
    assert "Dry run" in result.output
    assert not list(target.glob("*.md"))


def test_summarize_nothing_to_do_when_all_done(runner, tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()

    (source / "doc.pdf").write_bytes(b"fake")
    (target / "doc.md").write_text("existing")

    result = runner.invoke(app, ["summarize", str(source), "--target", str(target)])
    assert result.exit_code == 0
    assert "Nothing to do" in result.output


def test_summarize_rejects_non_pdf_file(runner, tmp_path):
    txt = tmp_path / "notes.txt"
    txt.write_text("not a pdf")
    result = runner.invoke(app, ["summarize", str(txt)])
    assert result.exit_code != 0


def test_summarize_rejects_invalid_mode(runner, tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"fake")
    target = tmp_path / "out"
    result = runner.invoke(app, ["summarize", str(pdf), "--target", str(target), "--mode", "clodu"])
    assert result.exit_code != 0
    assert "Invalid mode" in result.output


def test_summarize_processes_pdf_with_mocked_llm(runner, tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    (source / "paper.pdf").write_bytes(b"fake")

    mock_result = MagicMock()
    mock_result.text = "Extracted text"
    mock_result.pages = 1

    mock_llm = MagicMock()
    mock_llm.skill_name = "academic"
    mock_llm.model_name = "llama3"
    mock_llm.lang = "en"
    mock_llm.summarize.return_value = "# Summary\n\nKey points."

    with (
        patch("eidos.commands.summarize.PDFProcessor.extract", return_value=mock_result),
        patch("eidos.commands.summarize.LLMHandler", return_value=mock_llm),
    ):
        result = runner.invoke(
            app,
            ["summarize", str(source), "--target", str(target), "--mode", "local"],
            input="y\n",
        )

    assert result.exit_code == 0
    md_files = list(target.glob("*.md"))
    assert len(md_files) == 1
    content = md_files[0].read_text()
    assert "Key points." in content


def test_summarize_chunks_pdf_with_mocked_llm(runner, tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    (source / "paper.pdf").write_bytes(b"fake")

    mock_pages = MagicMock()
    mock_pages.pages = 5
    mock_pages.page_texts = ["p1", "p2", "p3", "p4", "p5"]

    mock_llm = MagicMock()
    mock_llm.skill_name = "academic"
    mock_llm.model_name = "llama3"
    mock_llm.lang = "en"
    mock_llm.summarize.side_effect = ["S1", "S2", "S3"]
    mock_llm.combine_summaries.return_value = "FINAL"

    with (
        patch("eidos.commands.summarize.PDFProcessor.extract_pages", return_value=mock_pages),
        patch("eidos.commands.summarize.LLMHandler", return_value=mock_llm),
    ):
        result = runner.invoke(
            app,
            [
                "summarize",
                str(source),
                "--target",
                str(target),
                "--mode",
                "local",
                "--chunk-pages",
                "2",
            ],
            input="y\n",
        )

    assert result.exit_code == 0
    md_files = list(target.glob("*.md"))
    assert len(md_files) == 1
    content = md_files[0].read_text()
    assert "FINAL" in content
    assert mock_llm.summarize.call_count == 3
    mock_llm.combine_summaries.assert_called_once()


def test_summarize_warns_on_large_pdf_without_chunking(runner, tmp_path):
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir()
    target.mkdir()
    (source / "paper.pdf").write_bytes(b"fake")

    mock_result = MagicMock()
    mock_result.text = "x"
    mock_result.pages = 999

    mock_llm = MagicMock()
    mock_llm.skill_name = "academic"
    mock_llm.model_name = "llama3"
    mock_llm.lang = "en"
    mock_llm.summarize.return_value = "# Summary\n\nKey points."

    with (
        patch("eidos.commands.summarize.PDFProcessor.extract", return_value=mock_result),
        patch("eidos.commands.summarize.LLMHandler", return_value=mock_llm),
    ):
        result = runner.invoke(
            app,
            ["summarize", str(source), "--target", str(target), "--mode", "local"],
            input="y\n",
        )

    assert result.exit_code == 0
    assert "Large PDF detected" in result.output


# ── models ────────────────────────────────────────────────────────────────────


def test_models_list_exit_code(runner):
    with patch("eidos.commands.models.ollama.Client") as mock_client:
        mock_client.return_value.list.side_effect = Exception("not found")
        result = runner.invoke(app, ["models", "list"])
    assert result.exit_code == 1


def test_models_list_uses_configured_ollama_base_url(runner):
    fake_resp = MagicMock()
    fake_resp.models = [MagicMock(model="llama3")]

    with patch("eidos.commands.models.ollama.Client") as mock_client:
        mock_client.return_value.list.return_value = fake_resp
        result = runner.invoke(app, ["models", "list"])

    assert result.exit_code == 0
    mock_client.assert_called_once_with(host="http://localhost:11434")


# ── study / quiz (smoke tests) ───────────────────────────────────────────────


def test_study_help(runner):
    result = runner.invoke(app, ["study", "--help"])
    assert result.exit_code == 0
    assert "study" in result.output.lower()


def test_quiz_help(runner):
    result = runner.invoke(app, ["quiz", "--help"])
    assert result.exit_code == 0


def test_evaluate_me_alias_help(runner):
    result = runner.invoke(app, ["evaluate-me", "--help"])
    assert result.exit_code == 0


def test_study_fails_on_missing_directory(runner, tmp_path):
    nonexistent = tmp_path / "does_not_exist"
    result = runner.invoke(app, ["study", str(nonexistent)])
    assert result.exit_code != 0


def test_quiz_fails_on_missing_directory(runner, tmp_path):
    nonexistent = tmp_path / "does_not_exist"
    result = runner.invoke(app, ["quiz", str(nonexistent)])
    assert result.exit_code != 0


def test_evaluate_me_alias_still_works(runner, tmp_path):
    nonexistent = tmp_path / "does_not_exist"
    result = runner.invoke(app, ["evaluate-me", str(nonexistent)])
    assert result.exit_code != 0


def test_study_anki_uses_spanish_labels_with_lang_flag(runner, tmp_path):
    cards = tmp_path / "cards.csv"
    cards.write_text("Pregunta de prueba;Respuesta de prueba\n", encoding="utf-8")

    with patch("eidos.commands.study.typer.getchar", side_effect=["q"]):
        result = runner.invoke(app, ["study", "anki", str(cards), "--lang", "es"])

    assert result.exit_code == 0
    assert "Tarjetas Anki" in result.output
    assert "Tarjeta 1/1" in result.output
    assert "Pregunta" in result.output


def test_study_anki_unknown_lang_falls_back_to_english(runner, tmp_path):
    cards = tmp_path / "cards.csv"
    cards.write_text("Test question;Test answer\n", encoding="utf-8")

    with patch("eidos.commands.study.typer.getchar", side_effect=["q"]):
        result = runner.invoke(app, ["study", "anki", str(cards), "--lang", "fr"])

    assert result.exit_code == 0
    assert "Unsupported language: fr" in result.output
    assert "Anki Flashcards" in result.output
    assert "Card 1/1" in result.output
    assert "Question" in result.output
