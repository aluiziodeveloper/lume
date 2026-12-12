"""In-process MCP server protocol tests using the official mcp.Client (RN01, RN09)."""

from pathlib import Path

import pytest
from mcp import Client

from lume.mcp_server import create_mcp_server


def _first_text(result: object) -> str:
    content = getattr(result, "content", [])
    return "\n".join(getattr(item, "text", "") for item in content)


@pytest.mark.anyio
async def test_mcp_server_lists_all_four_tools_with_schemas(tmp_path: Path) -> None:
    server = create_mcp_server(tmp_path)

    async with Client(server) as client:
        response = await client.list_tools()

    tools = {tool.name: tool for tool in response.tools}
    assert set(tools) == {"list_notes", "search_notes", "read_note", "add_task"}
    assert "query" in tools["search_notes"].input_schema["properties"]
    assert "name" in tools["read_note"].input_schema["properties"]
    assert "title" in tools["add_task"].input_schema["properties"]


@pytest.mark.anyio
async def test_mcp_server_executes_all_notes_tools_and_keeps_stdout_clean(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "reuniao.md").write_text(
        "# Reunião\nRevisar métricas na sexta.\n", encoding="utf-8"
    )
    server = create_mcp_server(tmp_path)

    async with Client(server) as client:
        listed = await client.call_tool("list_notes", {})
        searched = await client.call_tool("search_notes", {"query": "métricas"})
        content = await client.call_tool("read_note", {"name": "reuniao.md"})
        added = await client.call_tool("add_task", {"title": "Validar MCP"})

    assert listed.is_error is False
    assert "reuniao.md" in _first_text(listed)
    assert searched.is_error is False
    assert "reuniao.md:2" in _first_text(searched)
    assert content.is_error is False
    assert "Revisar métricas na sexta." in _first_text(content)
    assert added.is_error is False
    assert "- [ ] Validar MCP" in (tmp_path / "tarefas.md").read_text(encoding="utf-8")
    assert capsys.readouterr().out == ""


@pytest.mark.anyio
async def test_mcp_server_returns_structured_error_on_path_traversal(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (tmp_path / "segredo.md").write_text("confidencial\n", encoding="utf-8")
    server = create_mcp_server(notes_dir)

    async with Client(server) as client:
        result = await client.call_tool("read_note", {"name": "../segredo.md"})

    assert result.is_error is True
    assert "escapes the notes directory" in _first_text(result)
