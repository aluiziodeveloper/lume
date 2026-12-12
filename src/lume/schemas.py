"""Pydantic data contracts for Lume."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TaskItem(BaseModel):
    """Single actionable task extracted from a Markdown note."""

    model_config = ConfigDict(frozen=True)

    title: str = Field(min_length=1, description="Short description of the task.")
    owner: str | None = Field(default=None, description="Person responsible, if mentioned.")


class TaskList(BaseModel):
    """Structured list of tasks extracted from a note (RN05)."""

    model_config = ConfigDict(frozen=True)

    tasks: list[TaskItem] = Field(default_factory=list)


class SearchMatch(BaseModel):
    """Single matching line returned by search_notes (RN02)."""

    model_config = ConfigDict(frozen=True)

    note: str
    line_number: int = Field(ge=1)
    excerpt: str


class AgentConfig(BaseModel):
    """Runtime settings for the agent loop (RN07)."""

    model_config = ConfigDict(frozen=True)

    model: str = Field(default="qwen3:1.7b", min_length=1)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_steps: int = Field(default=5, ge=1)
    system_prompt: str = (
        "Você é o Lume, um assistente pessoal de anotações em português. "
        "Use as ferramentas disponíveis para consultar notas e registrar tarefas."
    )


class ToolCallRecord(BaseModel):
    """Immutable trace entry for a single tool execution (RN08)."""

    model_config = ConfigDict(frozen=True)

    step: int = Field(ge=1)
    name: str
    arguments: dict[str, Any]
    result_preview: str
    is_error: bool = False


class AgentResult(BaseModel):
    """Structured outcome of an agent run (RN07, RN08)."""

    model_config = ConfigDict(frozen=True)

    answer: str
    trace: list[ToolCallRecord] = Field(default_factory=list)
    steps_used: int = Field(ge=1)
    stop_reason: Literal["completed", "max_steps"]
