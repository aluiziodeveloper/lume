"""Real contract tests against a local Ollama server.

Excluded from the default test suite (`uv run pytest`). Run explicitly with:
    uv run pytest -m ollama
"""

from pathlib import Path

import pytest

from lume.extractor import extract_tasks
from lume.llm import DEFAULT_MODEL, ask_model, chat_with_ollama
from lume.mcp_client import ask_with_mcp
from lume.schemas import AgentConfig
from lume.tools import build_local_tools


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


@pytest.mark.ollama
def test_ollama_requests_search_notes_tool_call() -> None:
    dispatcher = build_local_tools(Path("notes"))

    response = chat_with_ollama(
        [
            {
                "role": "system",
                "content": "Você é o Lume. Use as ferramentas para consultar as notas.",
            },
            {
                "role": "user",
                "content": "Busque nas notas onde aparece a palavra métricas.",
            },
        ],
        model=DEFAULT_MODEL,
        temperature=0.0,
        tools=dispatcher.schemas,
    )

    tool_calls = response.message.tool_calls or []
    assert len(tool_calls) >= 1
    assert tool_calls[0].function.name == "search_notes"


@pytest.mark.ollama
@pytest.mark.anyio
async def test_ollama_answers_note_question_via_mcp_stdio() -> None:
    result = await ask_with_mcp(
        "Leia a nota reuniao-terca.md e diga quem vai atualizar o relatório de métricas.",
        notes_dir=Path("notes"),
        config=AgentConfig(model=DEFAULT_MODEL, temperature=0.0, max_steps=4),
    )

    assert result.stop_reason == "completed"
    assert any(entry.name in {"read_note", "search_notes"} for entry in result.trace)
    assert "ana" in result.answer.lower()
