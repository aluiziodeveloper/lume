"""Pydantic data contracts for Lume."""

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
