"""Structured task extraction from notes using Pydantic and Ollama format."""

from pydantic import ValidationError

from lume.errors import StructuredOutputError
from lume.llm import DEFAULT_MODEL, ChatFn, chat_with_ollama, extract_message_content
from lume.schemas import TaskList

EXTRACTION_SYSTEM_PROMPT = (
    "Extraia todas as tarefas acionáveis da nota em português. "
    "Responda apenas com JSON compatível com o esquema fornecido."
)


def extract_tasks(
    note_text: str,
    *,
    model: str = DEFAULT_MODEL,
    chat_fn: ChatFn = chat_with_ollama,
) -> TaskList:
    """Extract and validate tasks from a note against the TaskList schema (RN05)."""
    messages = [
        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": note_text},
    ]
    response = chat_fn(
        messages,
        model=model,
        temperature=0.0,
        format_schema=TaskList.model_json_schema(),
    )
    raw = extract_message_content(response).strip()
    try:
        return TaskList.model_validate_json(raw)
    except ValidationError as exc:
        raise StructuredOutputError(f"Resposta do modelo fora do esquema TaskList: {exc}") from exc
