"""Command-line interface for Lume (ask, extract, server)."""

import argparse
import asyncio
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from lume.errors import LumeError
from lume.extractor import extract_tasks
from lume.llm import DEFAULT_MODEL, AsyncChatFn, ChatFn, async_chat_with_ollama, chat_with_ollama
from lume.mcp_client import ask_with_mcp
from lume.mcp_server import run_stdio_server
from lume.notes import read_note
from lume.schemas import AgentConfig, AgentResult


def format_agent_output(result: AgentResult) -> str:
    """Format the tool call trace and final answer for terminal display (RN08)."""
    lines: list[str] = []
    if result.trace:
        lines.append("Ferramentas chamadas:")
        for entry in result.trace:
            args_json = json.dumps(entry.arguments, ensure_ascii=False)
            status = "erro" if entry.is_error else "ok"
            lines.append(f"  [passo {entry.step}] {entry.name}({args_json}) -> {status}")
        lines.append("")
    lines.append(result.answer)
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lume",
        description="Assistente local de anotações em Python com Ollama, Pydantic e MCP.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    ask_cmd = subparsers.add_parser("ask", help="Faz uma pergunta ao agente usando o servidor MCP.")
    ask_cmd.add_argument("question", help="Pergunta sobre as suas notas.")
    ask_cmd.add_argument("--notes-dir", type=Path, default=Path("notes"))
    ask_cmd.add_argument("--model", default=DEFAULT_MODEL)
    ask_cmd.add_argument("--max-steps", type=int, default=5)

    extract_cmd = subparsers.add_parser(
        "extract", help="Extrai tarefas estruturadas de uma nota com Pydantic."
    )
    extract_cmd.add_argument("note", help="Nome do arquivo .md dentro da pasta de notas.")
    extract_cmd.add_argument("--notes-dir", type=Path, default=Path("notes"))
    extract_cmd.add_argument("--model", default=DEFAULT_MODEL)

    server_cmd = subparsers.add_parser("server", help="Inicia o servidor MCP de notas via stdio.")
    server_cmd.add_argument("--notes-dir", type=Path, default=Path("notes"))

    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    chat_fn: ChatFn = chat_with_ollama,
    async_chat_fn: AsyncChatFn = async_chat_with_ollama,
) -> int:
    """Run the Lume CLI and return a POSIX exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "server":
            run_stdio_server(args.notes_dir)
            return 0

        if args.command == "extract":
            note_text = read_note(args.notes_dir, args.note)
            task_list = extract_tasks(note_text, model=args.model, chat_fn=chat_fn)
            print(task_list.model_dump_json(indent=2))
            return 0

        config = AgentConfig(model=args.model, max_steps=args.max_steps)
        result = asyncio.run(
            ask_with_mcp(
                args.question,
                notes_dir=args.notes_dir,
                chat_fn=async_chat_fn,
                config=config,
            )
        )
        print(format_agent_output(result))
        return 0
    except LumeError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
