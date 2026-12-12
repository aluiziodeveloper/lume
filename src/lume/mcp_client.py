"""MCP client connecting Lume's agent to the notes server over stdio."""

import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from mcp import Client, MCPError, StdioServerParameters, Tool

from lume.agent import run_agent_async
from lume.llm import AsyncChatFn, async_chat_with_ollama
from lume.schemas import AgentConfig, AgentResult
from lume.tools import ToolExecutionResult


def mcp_tools_to_ollama(tools: Sequence[Tool]) -> list[dict[str, Any]]:
    """Translate MCP Tool definitions into Ollama tool schemas."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.input_schema,
            },
        }
        for tool in tools
    ]


def extract_tool_text(result: Any) -> str:
    """Extract plain text content from an MCP CallToolResult."""
    parts = [getattr(item, "text", "") for item in getattr(result, "content", [])]
    return "\n".join(part for part in parts if part)


async def ask_with_mcp(
    question: str,
    *,
    notes_dir: Path,
    chat_fn: AsyncChatFn = async_chat_with_ollama,
    config: AgentConfig | None = None,
) -> AgentResult:
    """Spawn the Lume MCP server over stdio, discover tools, and run the agent."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "lume.mcp_server", "--notes-dir", str(notes_dir)],
    )
    async with Client(server_params) as client:
        listed = await client.list_tools()
        tool_schemas = mcp_tools_to_ollama(listed.tools)
        known_tools = {tool.name for tool in listed.tools}

        async def execute_mcp_tool(name: str, arguments: Mapping[str, Any]) -> ToolExecutionResult:
            if name not in known_tools:
                return ToolExecutionResult(
                    output=f"Erro: ferramenta desconhecida '{name}'.",
                    is_error=True,
                )
            try:
                call_result = await client.call_tool(name, dict(arguments))
            except MCPError as exc:
                return ToolExecutionResult(output=f"Erro MCP em '{name}': {exc}", is_error=True)
            return ToolExecutionResult(
                output=extract_tool_text(call_result),
                is_error=bool(call_result.is_error),
            )

        return await run_agent_async(
            question,
            tool_schemas=tool_schemas,
            execute_tool=execute_mcp_tool,
            chat_fn=chat_fn,
            config=config,
        )
