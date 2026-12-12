"""Real contract tests against a local Ollama server.

Excluded from the default test suite (`uv run pytest`). Run explicitly with:
    uv run pytest -m ollama
"""

from pathlib import Path

import pytest

from lume.extractor import extract_tasks
from lume.llm import DEFAULT_MODEL, ask_model


@pytest.mark.ollama
def test_ollama_answers_simple_prompt_in_portuguese() -> None:
    answer = ask_model(
        "Responda apenas com a palavra: pronto.",
        model=DEFAULT_MODEL,
        temperature=0.0,
    )

    assert "pronto" in answer.lower()


@pytest.mark.ollama
def test_ollama_extracts_structured_tasks_from_meeting_note() -> None:
    note_text = Path("notes/reuniao-terca.md").read_text(encoding="utf-8")

    result = extract_tasks(note_text, model=DEFAULT_MODEL)

    assert len(result.tasks) >= 3
    assert all(task.title.strip() for task in result.tasks)
