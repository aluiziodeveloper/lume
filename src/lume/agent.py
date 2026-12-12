"""Agent loop (sync and async) with step limit and tool call trace (RN07, RN08)."""

from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any

from lume.llm import (
    AsyncChatFn,
    ChatFn,
    async_chat_with_ollama,
    chat_with_ollama,
    extract_message_content,
)
from lume.schemas import AgentConfig, AgentResult, ToolCallRecord
from lume.tools import ToolExecutionResult

ToolExecutor = Callable[[str, Mapping[str, Any]], ToolExecutionResult]
AsyncToolExecutor = Callable[[str, Mapping[str, Any]], Awaitable[ToolExecutionResult]]


def _extract_tool_calls(response: Any) -> list[tuple[str, dict[str, Any]]]:
    """Normalize tool calls from an Ollama response or dictionary double."""
    message = response["message"] if isinstance(response, Mapping) else response.message
    raw_calls = (
        message.get("tool_calls")
        if isinstance(message, Mapping)
        else getattr(message, "tool_calls", None)
    )
    if not raw_calls:
        return []

    parsed: list[tuple[str, dict[str, Any]]] = []
    for call in raw_calls:
        fn = call["function"] if isinstance(call, Mapping) else call.function
        name = fn["name"] if isinstance(fn, Mapping) else fn.name
        args = fn.get("arguments", {}) if isinstance(fn, Mapping) else (fn.arguments or {})
        parsed.append((str(name), dict(args)))
    return parsed


def _assistant_history_entry(response: Any) -> Any:
    """Extract the assistant message to append to the conversation history."""
    return response["message"] if isinstance(response, Mapping) else response.message


def _summarize_output(text: str, limit: int = 160) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return f"{compact[: limit - 3]}..."


def _max_steps_result(cfg: AgentConfig, trace: list[ToolCallRecord]) -> AgentResult:
    return AgentResult(
        answer=(
            f"Limite de {cfg.max_steps} passos atingido antes de concluir a resposta. "
            "Revise o rastro de ferramentas para entender o que aconteceu."
        ),
        trace=trace,
        steps_used=cfg.max_steps,
        stop_reason="max_steps",
    )


def run_agent(
    question: str,
    *,
    tool_schemas: Sequence[Mapping[str, Any]],
    execute_tool: ToolExecutor,
    chat_fn: ChatFn = chat_with_ollama,
    config: AgentConfig | None = None,
) -> AgentResult:
    """Run the synchronous agent loop with step budget and full trace (RN07, RN08)."""
    cfg = config or AgentConfig()
    messages: list[Any] = [
        {"role": "system", "content": cfg.system_prompt},
        {"role": "user", "content": question},
    ]
    trace: list[ToolCallRecord] = []

    for step in range(1, cfg.max_steps + 1):
        response = chat_fn(
            messages,
            model=cfg.model,
            temperature=cfg.temperature,
            tools=tool_schemas,
        )
        messages.append(_assistant_history_entry(response))
        tool_calls = _extract_tool_calls(response)

        if not tool_calls:
            return AgentResult(
                answer=extract_message_content(response).strip(),
                trace=trace,
                steps_used=step,
                stop_reason="completed",
            )

        for name, arguments in tool_calls:
            outcome = execute_tool(name, arguments)
            trace.append(
                ToolCallRecord(
                    step=step,
                    name=name,
                    arguments=arguments,
                    result_preview=_summarize_output(outcome.output),
                    is_error=outcome.is_error,
                )
            )
            messages.append({"role": "tool", "tool_name": name, "content": outcome.output})

    return _max_steps_result(cfg, trace)


async def run_agent_async(
    question: str,
    *,
    tool_schemas: Sequence[Mapping[str, Any]],
    execute_tool: AsyncToolExecutor,
    chat_fn: AsyncChatFn = async_chat_with_ollama,
    config: AgentConfig | None = None,
) -> AgentResult:
    """Run the asynchronous agent loop connected to MCP tools (RN07, RN08)."""
    cfg = config or AgentConfig()
    messages: list[Any] = [
        {"role": "system", "content": cfg.system_prompt},
        {"role": "user", "content": question},
    ]
    trace: list[ToolCallRecord] = []

    for step in range(1, cfg.max_steps + 1):
        response = await chat_fn(
            messages,
            model=cfg.model,
            temperature=cfg.temperature,
            tools=tool_schemas,
        )
        messages.append(_assistant_history_entry(response))
        tool_calls = _extract_tool_calls(response)

        if not tool_calls:
            return AgentResult(
                answer=extract_message_content(response).strip(),
                trace=trace,
                steps_used=step,
                stop_reason="completed",
            )

        for name, arguments in tool_calls:
            outcome = await execute_tool(name, arguments)
            trace.append(
                ToolCallRecord(
                    step=step,
                    name=name,
                    arguments=arguments,
                    result_preview=_summarize_output(outcome.output),
                    is_error=outcome.is_error,
                )
            )
            messages.append({"role": "tool", "tool_name": name, "content": outcome.output})

    return _max_steps_result(cfg, trace)
