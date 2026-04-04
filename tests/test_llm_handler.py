from unittest.mock import MagicMock, patch

import pytest

from eidos.llm_handler import LLMHandler


@pytest.fixture
def mock_backend():
    backend = MagicMock()
    backend.model_name = "test-model"
    backend.generate.return_value = "Summary response"
    backend.generate_chat.return_value = "Chat response"
    return backend


@pytest.fixture
def handler(mock_backend):
    with patch("eidos.llm_handler._make_backend", return_value=mock_backend):
        h = LLMHandler(mode="local", skill="academic", lang="en")
    return h, mock_backend


# ── properties ────────────────────────────────────────────────────────────────


def test_model_name_property(handler):
    h, _ = handler
    assert h.model_name == "test-model"


def test_skill_name_property(handler):
    h, _ = handler
    assert h.skill_name == "academic"


def test_lang_property(handler):
    h, _ = handler
    assert h.lang == "en"


def test_invalid_lang_falls_back_to_english(mock_backend):
    with patch("eidos.llm_handler._make_backend", return_value=mock_backend):
        h = LLMHandler(mode="local", skill="academic", lang="fr")
    assert h.lang == "en"


# ── summarize ─────────────────────────────────────────────────────────────────


def test_summarize_returns_backend_response(handler):
    h, backend = handler
    result = h.summarize("Some document text")
    assert result == "Summary response"


def test_summarize_calls_backend_generate(handler):
    h, backend = handler
    h.summarize("text")
    backend.generate.assert_called_once()


def test_summarize_passes_system_and_message(handler):
    h, backend = handler
    h.summarize("document text")
    call_kwargs = backend.generate.call_args.kwargs
    assert "system" in call_kwargs
    assert "message" in call_kwargs


def test_summarize_empty_text_skips_backend(handler):
    h, backend = handler
    result = h.summarize("   ")
    assert "No extractable text" in result
    backend.generate.assert_not_called()


def test_summarize_retries_on_transient_failure(handler):
    h, backend = handler
    backend.generate.side_effect = [
        RuntimeError("timeout"),
        RuntimeError("timeout"),
        "Recovered",
    ]
    with patch("time.sleep"):
        result = h.summarize("text")
    assert result == "Recovered"
    assert backend.generate.call_count == 3


def test_summarize_raises_after_all_retries_exhausted(handler):
    h, backend = handler
    backend.generate.side_effect = RuntimeError("always fails")
    with patch("time.sleep"):
        with pytest.raises(RuntimeError, match="LLM failed"):
            h.summarize("text")


def test_summarize_total_attempts_is_three(handler):
    h, backend = handler
    backend.generate.side_effect = RuntimeError("fail")
    with patch("time.sleep"):
        with pytest.raises(RuntimeError):
            h.summarize("text")
    assert backend.generate.call_count == 3


# ── chat ──────────────────────────────────────────────────────────────────────


def test_chat_returns_backend_response(handler):
    h, backend = handler
    messages = [{"role": "user", "content": "Hello"}]
    result = h.chat(messages)
    assert result == "Chat response"


def test_chat_calls_generate_chat(handler):
    h, backend = handler
    messages = [{"role": "user", "content": "Hello"}]
    h.chat(messages)
    backend.generate_chat.assert_called_once()


def test_chat_passes_system_and_messages(handler):
    h, backend = handler
    messages = [{"role": "user", "content": "Hello"}]
    h.chat(messages)
    call_kwargs = backend.generate_chat.call_args.kwargs
    assert "system" in call_kwargs
    assert "messages" in call_kwargs
    assert call_kwargs["messages"] == messages


def test_chat_does_not_retry_on_failure(handler):
    h, backend = handler
    backend.generate_chat.side_effect = RuntimeError("fail")
    with pytest.raises(RuntimeError):
        h.chat([{"role": "user", "content": "Hi"}])
    assert backend.generate_chat.call_count == 1


# ── extract_tags ──────────────────────────────────────────────────────────────


def test_extract_tags_returns_list(handler):
    h, backend = handler
    backend.generate.return_value = "physics, thermodynamics, exam"
    tags = h.extract_tags("Some summary text")
    assert isinstance(tags, list)
    assert "physics" in tags
    assert "thermodynamics" in tags


def test_extract_tags_lowercases_and_strips(handler):
    h, backend = handler
    backend.generate.return_value = "  Physics , Exam , Laws "
    tags = h.extract_tags("text")
    assert tags == ["physics", "exam", "laws"]


def test_extract_tags_returns_empty_list_on_failure(handler):
    h, backend = handler
    backend.generate.side_effect = RuntimeError("backend error")
    tags = h.extract_tags("text")
    assert tags == []


def test_extract_tags_truncates_long_text(handler):
    h, backend = handler
    backend.generate.return_value = "tag1, tag2"
    long_text = "x" * 10_000
    h.extract_tags(long_text)
    call_kwargs = backend.generate.call_args.kwargs
    assert len(call_kwargs["message"]) <= 4000


# ── combine_summaries ─────────────────────────────────────────────────────────


def test_combine_summaries_empty_returns_placeholder(handler):
    h, backend = handler
    result = h.combine_summaries([])
    assert "No extractable text" in result
    backend.generate.assert_not_called()


def test_combine_summaries_single_returns_input(handler):
    h, backend = handler
    result = h.combine_summaries(["Only one"])
    assert result == "Only one"
    backend.generate.assert_not_called()


def test_combine_summaries_uses_backend_generate(handler):
    h, backend = handler
    backend.generate.return_value = "Combined"
    result = h.combine_summaries(["A", "B"], max_chars=5000)
    assert result == "Combined"
    backend.generate.assert_called()
