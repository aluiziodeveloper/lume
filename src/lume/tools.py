"""Explicit local tool registry and dispatcher for the agent (RN06)."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lume.errors import LumeError
from lume.notes import list_notes, search_notes

ToolHandler = Callable[[Mapping[str, Any]], str]


@dataclass(frozen=True)
class ToolExecutionResult:
    """Outcome of running a single tool call."""

    output: str
    is_error: bool = False


class ToolDispatcher:
    """Dispatches tool calls through an explicit mapping without eval or getattr (RN06)."""

    def __init__(
        self,
        handlers: Mapping[str, ToolHandler],
        schemas: list[dict[str, Any]],
    ) -> None:
        self._handlers = dict(handlers)
        self.schemas = list(schemas)

    def execute(self, name: str, arguments: Mapping[str, Any]) -> ToolExecutionResult:
        handler = self._handlers.get(name)
        if handler is None:
            return ToolExecutionResult(
                output=f"Erro: ferramenta desconhecida '{name}'.",
                is_error=True,
            )
        try:
            return ToolExecutionResult(output=handler(arguments), is_error=False)
        except (LumeError, KeyError, TypeError, ValueError) as exc:
            return ToolExecutionResult(output=f"Erro ao executar '{name}': {exc}", is_error=True)


def build_local_tools(notes_dir: Path) -> ToolDispatcher:
    """Create the local tool dispatcher with list_notes and search_notes."""

    def handle_list_notes(_args: Mapping[str, Any]) -> str:
        notes = list_notes(notes_dir)
        return "\n".join(notes) if notes else "Nenhuma nota encontrada."

    def handle_search_notes(args: Mapping[str, Any]) -> str:
        query = args.get("query")
        if not isinstance(query, str) or not query.strip():
            raise ValueError("O argumento 'query' deve ser uma string não vazia.")
        matches = search_notes(notes_dir, query)
        if not matches:
            return f"Nenhum trecho encontrado para '{query}'."
        return "\n".join(f"{m.note}:{m.line_number}: {m.excerpt}" for m in matches)

    schemas = [
        {
            "type": "function",
            "function": {
                "name": "list_notes",
                "description": "Lista os arquivos Markdown disponíveis na pasta de notas.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "search_notes",
                "description": "Busca um termo nas notas e retorna arquivo, linha e trecho.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Termo a procurar nas notas.",
                        }
                    },
                    "required": ["query"],
                },
            },
        },
    ]
    return ToolDispatcher(
        handlers={"list_notes": handle_list_notes, "search_notes": handle_search_notes},
        schemas=schemas,
    )
