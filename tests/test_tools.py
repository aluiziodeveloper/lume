"""Tests for explicit tool registry and dispatcher (RN06)."""

from pathlib import Path

from lume.tools import build_local_tools


def test_dispatcher_lists_notes_from_directory(tmp_path: Path) -> None:
    (tmp_path / "reuniao.md").write_text("# Reunião\n", encoding="utf-8")
    dispatcher = build_local_tools(tmp_path)

    result = dispatcher.execute("list_notes", {})

    assert result.is_error is False
    assert result.output == "reuniao.md"


def test_dispatcher_searches_notes_and_formats_matches(tmp_path: Path) -> None:
    (tmp_path / "reuniao.md").write_text("Ana vai atualizar o relatório\n", encoding="utf-8")
    dispatcher = build_local_tools(tmp_path)

    result = dispatcher.execute("search_notes", {"query": "relatório"})

    assert result.is_error is False
    assert result.output == "reuniao.md:1: Ana vai atualizar o relatório"


def test_dispatcher_returns_friendly_message_when_search_finds_nothing(tmp_path: Path) -> None:
    (tmp_path / "reuniao.md").write_text("Texto qualquer\n", encoding="utf-8")
    dispatcher = build_local_tools(tmp_path)

    result = dispatcher.execute("search_notes", {"query": "ausente"})

    assert result.is_error is False
    assert "Nenhum trecho encontrado" in result.output


def test_dispatcher_handles_unknown_tool_without_crashing(tmp_path: Path) -> None:
    dispatcher = build_local_tools(tmp_path)

    result = dispatcher.execute("delete_all", {})

    assert result.is_error is True
    assert "ferramenta desconhecida 'delete_all'" in result.output


def test_dispatcher_handles_invalid_tool_arguments(tmp_path: Path) -> None:
    dispatcher = build_local_tools(tmp_path)

    result = dispatcher.execute("search_notes", {"query": ""})

    assert result.is_error is True
    assert "query" in result.output
