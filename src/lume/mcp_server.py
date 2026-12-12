"""MCP server exposing Lume's notes operations over stdio (RN09)."""

import argparse
from collections.abc import Sequence
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from lume.errors import NoteAccessError
from lume.notes import add_task, list_notes, read_note, search_notes


def create_mcp_server(notes_dir: Path) -> MCPServer:
    """Create a thin MCPServer delegating all logic to lume.notes (RN09)."""
    server = MCPServer("lume-notes", version="0.1.0")

    @server.tool(name="list_notes")
    def tool_list_notes() -> str:
        """List available Markdown notes in the notes directory."""
        try:
            notes = list_notes(notes_dir)
        except NoteAccessError as exc:
            raise ToolError(str(exc)) from exc
        return "\n".join(notes) if notes else "Nenhuma nota encontrada."

    @server.tool(name="search_notes")
    def tool_search_notes(query: str) -> str:
        """Search notes for a literal term and return file, line number, and excerpt."""
        try:
            matches = search_notes(notes_dir, query)
        except NoteAccessError as exc:
            raise ToolError(str(exc)) from exc
        if not matches:
            return f"Nenhum trecho encontrado para '{query}'."
        return "\n".join(f"{m.note}:{m.line_number}: {m.excerpt}" for m in matches)

    @server.tool(name="read_note")
    def tool_read_note(name: str) -> str:
        """Read the full content of a Markdown note by its file name."""
        try:
            return read_note(notes_dir, name)
        except NoteAccessError as exc:
            raise ToolError(str(exc)) from exc

    @server.tool(name="add_task")
    def tool_add_task(title: str) -> str:
        """Append a new task item to tarefas.md inside the notes directory."""
        try:
            return add_task(notes_dir, title)
        except NoteAccessError as exc:
            raise ToolError(str(exc)) from exc

    return server


def run_stdio_server(notes_dir: Path) -> None:
    """Run the MCP notes server over stdio transport (RN09)."""
    server = create_mcp_server(notes_dir)
    server.run(transport="stdio")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Lume MCP notes server over stdio.")
    parser.add_argument(
        "--notes-dir",
        type=Path,
        default=Path("notes"),
        help="Path to the Markdown notes directory.",
    )
    args = parser.parse_args(argv)
    run_stdio_server(args.notes_dir)


if __name__ == "__main__":
    main()
