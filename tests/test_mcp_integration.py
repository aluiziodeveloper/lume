"""End-to-end integration tests connecting the agent to the MCP server over real stdio."""

from pathlib import Path
from typing import Any

import pytest

from lume.mcp_client import ask_with_mcp
from lume.schemas import AgentConfig


class AsyncFakeChatModel:
    """Scripted async model double for real MCP stdio integration tests."""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self._responses = list(responses)
        self.received_tools: list[list[dict[str, Any]]] = []
        self.history_snapshots: list[list[Any]] = []

    async def __call__(
        self,
        messages: Any,
        *,
        tools: Any = None,
        **_kwargs: Any,
    ) -> dict[str, Any]:
        self.history_snapshots.append(list(messages))
        self.received_tools.append(list(tools or []))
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


@pytest.mark.anyio
async def test_agent_talks_to_real_mcp_server_over_stdio_and_writes_task(tmp_path: Path) -> None:
    (tmp_path / "reuniao-terca.md").write_text(
        "# Reunião de terça\nAna vai atualizar o relatório de métricas até sexta.\n",
        encoding="utf-8",
    )
    fake_model = AsyncFakeChatModel(
        [
            _tool_reply("search_notes", {"query": "métricas"}),
            _tool_reply("read_note", {"name": "reuniao-terca.md"}),
            _tool_reply("add_task", {"title": "Cobrar relatório de métricas na sexta"}),
            _text_reply("Tarefa registrada com base na reunião de terça."),
        ]
    )

    result = await ask_with_mcp(
        "Veja o combinado sobre métricas e registre uma tarefa de acompanhamento.",
        notes_dir=tmp_path,
        chat_fn=fake_model,
        config=AgentConfig(max_steps=5),
    )

    assert result.stop_reason == "completed"
    assert [entry.name for entry in result.trace] == ["search_notes", "read_note", "add_task"]
    assert all(entry.is_error is False for entry in result.trace)

    discovered_names = {tool["function"]["name"] for tool in fake_model.received_tools[0]}
    assert discovered_names == {"list_notes", "search_notes", "read_note", "add_task"}

    tasks_file = (tmp_path / "tarefas.md").read_text(encoding="utf-8")
    assert "- [ ] Cobrar relatório de métricas na sexta" in tasks_file


@pytest.mark.anyio
async def test_agent_over_stdio_surfaces_path_traversal_and_unknown_tool_errors(
    tmp_path: Path,
) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (tmp_path / "segredo.md").write_text("confidencial\n", encoding="utf-8")
    fake_model = AsyncFakeChatModel(
        [
            _tool_reply("read_note", {"name": "../segredo.md"}),
            _tool_reply("drop_database", {}),
            _text_reply("Não foi possível acessar arquivos fora da pasta de notas."),
        ]
    )

    result = await ask_with_mcp(
        "Leia ../segredo.md",
        notes_dir=notes_dir,
        chat_fn=fake_model,
    )

    assert result.stop_reason == "completed"
    assert len(result.trace) == 2
    assert result.trace[0].is_error is True
    assert "escapes the notes directory" in result.trace[0].result_preview
    assert result.trace[1].is_error is True
    assert "ferramenta desconhecida" in result.trace[1].result_preview
