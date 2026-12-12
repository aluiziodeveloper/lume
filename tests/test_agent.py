"""Deterministic tests for the agent loop using a scripted model double (RN07, RN08)."""

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from lume.agent import run_agent
from lume.schemas import AgentConfig
from lume.tools import build_local_tools


class FakeChatModel:
    """Scripted chat double that returns queued responses and records conversation history."""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self._responses = list(responses)
        self.history_snapshots: list[list[Any]] = []

    def __call__(self, messages: Any, **_kwargs: Any) -> dict[str, Any]:
        self.history_snapshots.append(list(messages))
        return self._responses.pop(0)


def _tool_reply(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    return {
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"function": {"name": name, "arguments": arguments}}],
        }
    }


def _text_reply(content: str) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": content}}


def test_agent_answers_directly_without_calling_tools(tmp_path: Path) -> None:
    dispatcher = build_local_tools(tmp_path)
    fake_model = FakeChatModel([_text_reply("Olá! Como posso ajudar nas suas notas?")])

    result = run_agent(
        "Oi",
        tool_schemas=dispatcher.schemas,
        execute_tool=dispatcher.execute,
        chat_fn=fake_model,
    )

    assert result.answer == "Olá! Como posso ajudar nas suas notas?"
    assert result.trace == []
    assert result.steps_used == 1
    assert result.stop_reason == "completed"


def test_agent_executes_real_tool_and_feeds_result_back_to_model(tmp_path: Path) -> None:
    (tmp_path / "reuniao-terca.md").write_text(
        "Ana vai atualizar o relatório de métricas até sexta.\n",
        encoding="utf-8",
    )
    dispatcher = build_local_tools(tmp_path)
    fake_model = FakeChatModel(
        [
            _tool_reply("search_notes", {"query": "métricas"}),
            _text_reply("Ana vai atualizar o relatório de métricas até sexta."),
        ]
    )

    result = run_agent(
        "Quem vai atualizar as métricas?",
        tool_schemas=dispatcher.schemas,
        execute_tool=dispatcher.execute,
        chat_fn=fake_model,
    )

    assert result.stop_reason == "completed"
    assert result.steps_used == 2
    assert len(result.trace) == 1
    assert result.trace[0].name == "search_notes"
    assert result.trace[0].arguments == {"query": "métricas"}
    assert result.trace[0].is_error is False
    assert "reuniao-terca.md:1" in result.trace[0].result_preview

    second_call_messages = fake_model.history_snapshots[1]
    assert second_call_messages[-1]["role"] == "tool"
    assert second_call_messages[-1]["tool_name"] == "search_notes"
    assert "Ana vai atualizar o relatório" in second_call_messages[-1]["content"]


def test_agent_supports_chained_tool_calls(tmp_path: Path) -> None:
    (tmp_path / "sprint.md").write_text("Meta: cobertura acima de 90%\n", encoding="utf-8")
    dispatcher = build_local_tools(tmp_path)
    fake_model = FakeChatModel(
        [
            _tool_reply("list_notes", {}),
            _tool_reply("search_notes", {"query": "cobertura"}),
            _text_reply("A meta é cobertura acima de 90%."),
        ]
    )

    result = run_agent(
        "Qual é a meta de cobertura?",
        tool_schemas=dispatcher.schemas,
        execute_tool=dispatcher.execute,
        chat_fn=fake_model,
    )

    assert result.stop_reason == "completed"
    assert result.steps_used == 3
    assert [entry.name for entry in result.trace] == ["list_notes", "search_notes"]


def test_agent_recovers_when_model_requests_unknown_tool(tmp_path: Path) -> None:
    dispatcher = build_local_tools(tmp_path)
    fake_model = FakeChatModel(
        [
            _tool_reply("delete_everything", {}),
            _text_reply("Essa ferramenta não existe, não fiz nenhuma alteração."),
        ]
    )

    result = run_agent(
        "Apague tudo",
        tool_schemas=dispatcher.schemas,
        execute_tool=dispatcher.execute,
        chat_fn=fake_model,
    )

    assert result.stop_reason == "completed"
    assert len(result.trace) == 1
    assert result.trace[0].is_error is True
    assert "ferramenta desconhecida" in result.trace[0].result_preview


def test_agent_stops_cleanly_when_max_steps_is_reached(tmp_path: Path) -> None:
    dispatcher = build_local_tools(tmp_path)
    fake_model = FakeChatModel(
        [
            _tool_reply("list_notes", {}),
            _tool_reply("list_notes", {}),
        ]
    )

    result = run_agent(
        "Fique listando notas",
        tool_schemas=dispatcher.schemas,
        execute_tool=dispatcher.execute,
        chat_fn=fake_model,
        config=AgentConfig(max_steps=2),
    )

    assert result.stop_reason == "max_steps"
    assert result.steps_used == 2
    assert len(result.trace) == 2
    assert "Limite de 2 passos atingido" in result.answer


def test_agent_config_rejects_non_positive_max_steps() -> None:
    with pytest.raises(ValidationError):
        AgentConfig(max_steps=0)
