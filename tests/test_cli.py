"""Tests for the Lume CLI subcommands and error handling."""

import json
from pathlib import Path
from typing import Any

import pytest

from lume.cli import main
from lume.errors import ModelUnavailableError


def test_cli_extract_prints_validated_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "reuniao.md").write_text("- Ana vai revisar o deploy.\n", encoding="utf-8")

    def fake_chat(_messages: Any, **_kwargs: Any) -> dict[str, Any]:
        return {
            "message": {
                "content": json.dumps({"tasks": [{"title": "Revisar o deploy", "owner": "Ana"}]})
            }
        }

    exit_code = main(
        ["extract", "reuniao.md", "--notes-dir", str(tmp_path)],
        chat_fn=fake_chat,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    parsed = json.loads(captured.out)
    assert parsed == {"tasks": [{"title": "Revisar o deploy", "owner": "Ana"}]}


def test_cli_ask_displays_tool_trace_and_answer(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (tmp_path / "reuniao.md").write_text("# Reunião\nMeta confirmada.\n", encoding="utf-8")
    replies = [
        {
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [{"function": {"name": "list_notes", "arguments": {}}}],
            }
        },
        {"message": {"role": "assistant", "content": "Você tem a nota reuniao.md."}},
    ]

    async def fake_async_chat(_messages: Any, **_kwargs: Any) -> dict[str, Any]:
        return replies.pop(0)

    exit_code = main(
        ["ask", "Quais notas existem?", "--notes-dir", str(tmp_path)],
        async_chat_fn=fake_async_chat,
    )

    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Ferramentas chamadas:" in captured.out
    assert "[passo 1] list_notes({}) -> ok" in captured.out
    assert "Você tem a nota reuniao.md." in captured.out


def test_cli_returns_nonzero_and_friendly_stderr_on_lume_error(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def offline_chat(_messages: Any, **_kwargs: Any) -> dict[str, Any]:
        raise ModelUnavailableError("Ollama offline.")

    (tmp_path / "nota.md").write_text("# Nota\n", encoding="utf-8")

    exit_code = main(
        ["extract", "nota.md", "--notes-dir", str(tmp_path)],
        chat_fn=offline_chat,
    )

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Erro: Ollama offline." in captured.err
