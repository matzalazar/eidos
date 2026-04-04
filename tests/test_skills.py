import dataclasses

import pytest

from eidos.skills import catalog
from eidos.skills.base import ui

# ── Skill dataclass ───────────────────────────────────────────────────────────


def test_skill_is_frozen():
    skill = catalog.get("academic")
    with pytest.raises(dataclasses.FrozenInstanceError):
        skill.name = "modified"  # type: ignore[misc]


def test_build_system_prompt_includes_spanish_rule():
    skill = catalog.get("academic")
    prompt = skill.build_system_prompt("es")
    assert "ESPAÑOL" in prompt


def test_build_system_prompt_includes_english_rule():
    skill = catalog.get("academic")
    prompt = skill.build_system_prompt("en")
    assert "ENGLISH" in prompt


def test_build_system_prompt_does_not_duplicate_lang_rule():
    skill = catalog.get("academic")
    prompt = skill.build_system_prompt("en")
    assert prompt.count("ENGLISH") == 1


def test_build_message_contains_document_text():
    skill = catalog.get("academic")
    msg = skill.build_message("My document text", lang="en")
    assert "My document text" in msg


def test_build_message_includes_english_reminder():
    skill = catalog.get("academic")
    msg = skill.build_message("text", lang="en")
    assert "FINAL REMINDER" in msg


def test_build_message_includes_spanish_reminder():
    skill = catalog.get("academic")
    msg = skill.build_message("text", lang="es")
    assert "RECORDATORIO" in msg


def test_user_template_must_have_text_placeholder():
    for skill in catalog.CATALOG.values():
        assert "{text}" in skill.user_template, (
            f"Skill '{skill.name}' user_template is missing {{text}} placeholder"
        )


# ── catalog ───────────────────────────────────────────────────────────────────


def test_catalog_contains_all_builtin_skills():
    expected = {"academic", "technical", "legal", "concise", "tutor", "evaluator", "anki"}
    assert expected == set(catalog.CATALOG.keys())


def test_catalog_default_is_academic():
    assert catalog.DEFAULT == "academic"


def test_catalog_get_known_skill():
    skill = catalog.get("academic")
    assert skill.name == "academic"


def test_catalog_get_unknown_raises_value_error():
    with pytest.raises(ValueError, match="Unknown skill"):
        catalog.get("nonexistent")


def test_catalog_get_error_lists_available():
    with pytest.raises(ValueError, match="academic"):
        catalog.get("nonexistent")


def test_tutor_skill_has_study_framing():
    tutor = catalog.get("tutor")
    assert "tutor" in tutor.system_prompt.lower() or "teach" in tutor.system_prompt.lower()


def test_evaluator_skill_has_quiz_framing():
    evaluator = catalog.get("evaluator")
    assert (
        "question" in evaluator.system_prompt.lower()
        or "quiz" in evaluator.system_prompt.lower()
        or "exam" in evaluator.system_prompt.lower()
    )


# ── ui() ──────────────────────────────────────────────────────────────────────


def test_ui_returns_spanish_string():
    result = ui("es", "you")
    assert result == "Tú"


def test_ui_returns_english_string():
    result = ui("en", "you")
    assert result == "You"


def test_ui_falls_back_to_english_for_unknown_lang():
    result = ui("fr", "you")
    assert result == "You"


def test_ui_returns_key_for_unknown_key():
    result = ui("en", "nonexistent_key")
    assert result == "nonexistent_key"


def test_ui_all_keys_defined_for_all_langs():
    """Both language dicts must have the same keys."""
    from eidos.skills.base import _UI_STRINGS

    keys_es = set(_UI_STRINGS["es"].keys())
    keys_en = set(_UI_STRINGS["en"].keys())
    assert keys_es == keys_en
