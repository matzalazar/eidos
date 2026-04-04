from dataclasses import dataclass

_LANG_RULES = {
    "es": "Responde SIEMPRE en ESPAÑOL, independientemente del idioma del texto fuente.",
    "en": "Always respond in ENGLISH, regardless of the source text language.",
}

_REMINDERS = {
    "es": (
        "\n\n--- RECORDATORIO FINAL ---\n"
        "Asegúrate de que este resumen sea tan completo que no necesite "
        "consultar el documento original."
    ),
    "en": (
        "\n\n--- FINAL REMINDER ---\n"
        "Make sure this summary is comprehensive enough that the reader "
        "won't need to consult the original document."
    ),
}

# UI strings for the interactive study/evaluation session.
# All user-facing text in the loop is keyed here so the session
# respects DEFAULT_LANG end-to-end.
_UI_STRINGS: dict[str, dict[str, str]] = {
    "es": {
        # ── Session control ───────────────────────────────────────────────────
        "exit_hint": "Escribe 'salir', 'exit' o 'fin' para terminar.",
        "eval_exit_hint": "Responde las preguntas. Escribe 'fin' o 'salir' para obtener tu informe final.",
        # ── Session titles ────────────────────────────────────────────────────
        "tutor_setup_title": "Configuración de Sesión de Estudio",
        "tutor_dir_title": "Selecciona un resumen para estudiar",
        "tutor_all_label": "Estudiar todos los archivos en este directorio",
        "tutor_select_file": "Selecciona un archivo",
        "tutor_title": "Sesión Interactiva",
        "eval_setup_title": "Configuración de Sesión de Evaluación",
        "eval_dir_title": "Selecciona el material para la evaluación",
        "eval_all_label": "Evaluar todos los archivos en este directorio",
        "eval_select": "Selecciona",
        "eval_title": "Sesión de Examen",
        # ── Prompts ───────────────────────────────────────────────────────────
        "enter_summary_file": "Ingresa el archivo de resumen (.md)",
        "you": "Tú",
        "your_answer": "Tu respuesta",
        # ── Status spinners ───────────────────────────────────────────────────
        "loading_session": "Cargando sesión…",
        "thinking_tutor": "El tutor está pensando…",
        "thinking_examiner_first": "El examinador está preparando la primera pregunta…",
        "thinking_examiner_score": "El examinador está calculando tu puntuación final…",
        "thinking_examiner_judge": "El examinador está evaluando tu respuesta…",
        # ── Labels ────────────────────────────────────────────────────────────
        "tutor_label": "Tutor:",
        "examiner_label": "Examinador:",
        "final_report": "Informe final:",
        "source_label": "Fuente",
        "skill_label": "Skill",
        # ── Session end ───────────────────────────────────────────────────────
        "session_ended_tutor": "Sesión finalizada. ¡A estudiar!",
        "session_aborted": "Evaluación cancelada.",
        # ── File selection ────────────────────────────────────────────────────
        "all_files_label": "Todos los archivos en",
        "no_notes": "No se encontraron archivos .md en el directorio seleccionado.",
        "pick_prompt": "Número de archivo",
        "invalid_pick": "Selección inválida.",
        "files_unit": "archivos",
        # ── Anki study ────────────────────────────────────────────────────────
        "anki_setup_title": "Configuración de Sesión Anki",
        "anki_enter_file": "Ingresa el archivo .csv de Anki",
        "anki_flashcards_title": "Tarjetas Anki: {name}",
        "anki_cards_found": "tarjetas encontradas. Pulsa Enter para revelar/continuar, 'q' para salir.",
        "anki_card_label": "Tarjeta",
        "anki_question_label": "Pregunta",
        "anki_answer_label": "Respuesta",
        "anki_next_card": "Pulsa cualquier tecla para la siguiente tarjeta…",
        "anki_session_finished": "¡Sesión de estudio finalizada!",
        "anki_no_cards": "No se encontraron tarjetas válidas (Pregunta;Respuesta) en el archivo.",
        "anki_file_not_found": "Archivo CSV no encontrado: {path}",
        "anki_read_failed": "No se pudo leer el CSV: {error}",
        "lang_fallback_warning": "Idioma no soportado: {lang}. Se usará inglés (en).",
        # ── Legacy / future use ───────────────────────────────────────────────
        "session_ended": "Sesión finalizada.",
        "thinking": "Pensando…",
        "notes_label": "Notas",
        "mode_label": "Modo",
        "subdir_col": "Subdirectorio",
        "files_col": "Archivos",
        "local_context_warning": (
            "[yellow]Aviso:[/yellow] El modo local tiene contexto limitado "
            "(4k–32k tokens). Considera seleccionar un subdirectorio con pocas notas."
        ),
    },
    "en": {
        # ── Session control ───────────────────────────────────────────────────
        "exit_hint": "Type 'exit', 'quit', 'bye' or 'fin' to end the session.",
        "eval_exit_hint": "Answer the questions. Type 'fin', 'exit' or 'quit' to get your final report.",
        # ── Session titles ────────────────────────────────────────────────────
        "tutor_setup_title": "Study Session Setup",
        "tutor_dir_title": "Select a summary to study",
        "tutor_all_label": "Study all files in this directory",
        "tutor_select_file": "Select a file",
        "tutor_title": "Interactive Session",
        "eval_setup_title": "Evaluation Session Setup",
        "eval_dir_title": "Select material for evaluation",
        "eval_all_label": "Evaluate everything in this directory",
        "eval_select": "Select",
        "eval_title": "Examination Session",
        # ── Prompts ───────────────────────────────────────────────────────────
        "enter_summary_file": "Enter Summary file (.md)",
        "you": "You",
        "your_answer": "Your Answer",
        # ── Status spinners ───────────────────────────────────────────────────
        "loading_session": "Loading session…",
        "thinking_tutor": "Tutor is thinking...",
        "thinking_examiner_first": "Examiner is preparing the first question...",
        "thinking_examiner_score": "Examiner is calculating your final score...",
        "thinking_examiner_judge": "Examiner is judging your answer...",
        # ── Labels ────────────────────────────────────────────────────────────
        "tutor_label": "Tutor:",
        "examiner_label": "Examiner:",
        "final_report": "Final Report:",
        "source_label": "Source",
        "skill_label": "Skill",
        # ── Session end ───────────────────────────────────────────────────────
        "session_ended_tutor": "Session ended. Happy studying!",
        "session_aborted": "Evaluation aborted.",
        # ── File selection ────────────────────────────────────────────────────
        "all_files_label": "All files in",
        "no_notes": "No .md files found in the selected directory.",
        "pick_prompt": "File number",
        "invalid_pick": "Invalid selection.",
        "files_unit": "files",
        # ── Anki study ────────────────────────────────────────────────────────
        "anki_setup_title": "Anki Study Session Setup",
        "anki_enter_file": "Enter Anki .csv file",
        "anki_flashcards_title": "Anki Flashcards: {name}",
        "anki_cards_found": "cards found. Press Enter to reveal/continue, 'q' to quit.",
        "anki_card_label": "Card",
        "anki_question_label": "Question",
        "anki_answer_label": "Answer",
        "anki_next_card": "Press any key for next card...",
        "anki_session_finished": "Study session finished!",
        "anki_no_cards": "No valid cards (Question;Answer) found in the file.",
        "anki_file_not_found": "CSV file not found: {path}",
        "anki_read_failed": "Failed to read CSV: {error}",
        "lang_fallback_warning": "Unsupported language: {lang}. Falling back to English (en).",
        # ── Legacy / future use ───────────────────────────────────────────────
        "session_ended": "Session ended.",
        "thinking": "Thinking…",
        "notes_label": "Notes",
        "mode_label": "Mode",
        "subdir_col": "Subdirectory",
        "files_col": "Files",
        "local_context_warning": (
            "[yellow]Warning:[/yellow] Local mode has limited context "
            "(4k–32k tokens). Consider selecting a subdirectory with fewer notes."
        ),
    },
}


def ui(lang: str, key: str) -> str:
    """Return the UI string for *lang* and *key*, falling back to English."""
    return _UI_STRINGS.get(lang, _UI_STRINGS["en"]).get(key, key)


@dataclass(frozen=True)
class Skill:
    """A named prompting strategy.

    Each skill defines how the LLM should approach a specific category of
    document.  Skills are self-contained: they carry both the system instruction
    (persona + rules) and the user-turn template (task framing).

    Attributes:
        name:           Short identifier used in the CLI (e.g. "academic").
        description:    One-line description shown in `eidos skills list`.
        system_prompt:  Persona and constraints sent as the system turn.
                        Must NOT include a language rule — that is injected
                        dynamically via ``build_system_prompt()``.
        user_template:  Task framing — must contain the literal ``{text}``
                        placeholder.
    """

    name: str
    description: str
    system_prompt: str
    user_template: str

    def build_system_prompt(self, lang: str = "en") -> str:
        """Return the system prompt with the appropriate language rule appended."""
        return self.system_prompt + "\n" + _LANG_RULES[lang]

    def build_message(self, text: str, lang: str = "en") -> str:
        """Return the fully formatted user-turn message for the given text."""
        return self.user_template.format(text=text) + _REMINDERS[lang]
