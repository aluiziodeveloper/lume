"""Tests for structured task extraction with Pydantic (RN05)."""

import json
from typing import Any

import pytest

from lume.errors import StructuredOutputError
from lume.extractor import extract_tasks
from lume.schemas import TaskItem, TaskList


def _scripted_chat(content: str, captured: list[dict[str, Any]] | None = None) -> Any:
    def fake_chat(messages: Any, **kwargs: Any) -> dict[str, Any]:
        if captured is not None:
            captured.append({"messages": messages, **kwargs})
        return {"message": {"content": content}}

    return fake_chat


def test_extract_tasks_validates_valid_json_and_sends_schema() -> None:
    captured: list[dict[str, Any]] = []
    payload = json.dumps(
        {
            "tasks": [
                {"title": "Atualizar relatório de métricas", "owner": "Ana"},
                {"title": "Revisar testes do servidor MCP", "owner": "Carlos"},
            ]
        }
    )

    result = extract_tasks("# Nota", chat_fn=_scripted_chat(payload, captured))

    assert result == TaskList(
        tasks=[
            TaskItem(title="Atualizar relatório de métricas", owner="Ana"),
            TaskItem(title="Revisar testes do servidor MCP", owner="Carlos"),
        ]
    )
    assert captured[0]["temperature"] == 0.0
    assert captured[0]["format_schema"] == TaskList.model_json_schema()


def test_extract_tasks_accepts_empty_task_list() -> None:
    result = extract_tasks("# Nota sem tarefas", chat_fn=_scripted_chat('{"tasks": []}'))

    assert result.tasks == []


def test_extract_tasks_raises_on_malformed_json() -> None:
    with pytest.raises(StructuredOutputError, match="fora do esquema TaskList"):
        extract_tasks("# Nota", chat_fn=_scripted_chat("{incompleto"))


def test_extract_tasks_raises_when_required_field_is_missing() -> None:
    bad_payload = json.dumps({"tasks": [{"owner": "Ana"}]})

    with pytest.raises(StructuredOutputError, match="fora do esquema TaskList"):
        extract_tasks("# Nota", chat_fn=_scripted_chat(bad_payload))


def test_extract_tasks_raises_when_task_title_is_empty() -> None:
    bad_payload = json.dumps({"tasks": [{"title": "", "owner": "Ana"}]})

    with pytest.raises(StructuredOutputError, match="fora do esquema TaskList"):
        extract_tasks("# Nota", chat_fn=_scripted_chat(bad_payload))
