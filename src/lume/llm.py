"""Local LLM communication via the official Ollama library."""

from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx
import ollama

from lume.errors import ModelUnavailableError

DEFAULT_MODEL = "qwen3:1.7b"
DEFAULT_TEMPERATURE = 0.2

ChatFn = Callable[..., Any]


def chat_with_ollama(
    messages: Sequence[Mapping[str, Any]],
    *,
    model: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE,
    format_schema: dict[str, Any] | None = None,
    tools: Sequence[Mapping[str, Any]] | None = None,
    client: Any | None = None,
) -> Any:
    """Send a chat request to local Ollama with think=False and friendly errors."""
    chat_callable = client.chat if client is not None else ollama.chat
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": list(messages),
        "think": False,
        "options": {"temperature": temperature},
    }
    if format_schema is not None:
        kwargs["format"] = format_schema
    if tools:
        kwargs["tools"] = list(tools)

    try:
        return chat_callable(**kwargs)
    except (ConnectionError, httpx.ConnectError) as exc:
        raise ModelUnavailableError(
            "Não foi possível conectar ao Ollama em http://127.0.0.1:11434. "
            "Verifique se o Ollama está em execução (ollama serve)."
        ) from exc
    except ollama.ResponseError as exc:
        raise ModelUnavailableError(
            f"O Ollama retornou um erro para o modelo '{model}': {exc.error}. "
            f"Confirme se o modelo foi baixado com `ollama pull {model}`."
        ) from exc


def extract_message_content(response: Any) -> str:
    """Read text content from an Ollama ChatResponse or dictionary double."""
    message = response["message"] if isinstance(response, Mapping) else response.message
    content = message["content"] if isinstance(message, Mapping) else message.content
    return str(content or "")


def ask_model(
    prompt: str,
    *,
    system_prompt: str | None = None,
    model: str = DEFAULT_MODEL,
    temperature: float = DEFAULT_TEMPERATURE,
    chat_fn: ChatFn = chat_with_ollama,
) -> str:
    """Send a single prompt to the model and return its text reply."""
    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    response = chat_fn(messages, model=model, temperature=temperature)
    return extract_message_content(response).strip()
