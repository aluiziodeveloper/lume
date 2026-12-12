"""Real contract tests against a local Ollama server.

Excluded from the default test suite (`uv run pytest`). Run explicitly with:
    uv run pytest -m ollama
"""

import pytest

from lume.llm import DEFAULT_MODEL, ask_model


@pytest.mark.ollama
def test_ollama_answers_simple_prompt_in_portuguese() -> None:
    answer = ask_model(
        "Responda apenas com a palavra: pronto.",
        model=DEFAULT_MODEL,
        temperature=0.0,
    )

    assert "pronto" in answer.lower()
