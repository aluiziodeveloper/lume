"""Tests for local LLM communication without requiring Ollama running."""

from typing import Any

import httpx
import ollama
import pytest

from lume.errors import ModelUnavailableError
from lume.llm import DEFAULT_MODEL, ask_model, async_chat_with_ollama, chat_with_ollama


class StubOllamaClient:
    """Records arguments passed to chat() and returns a scripted response."""

    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._response = response or {"message": {"content": "ok"}}
        self._error = error

    def chat(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        return self._response


class AsyncStubOllamaClient:
    """Async equivalent of StubOllamaClient."""

    def __init__(self, response: Any = None, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._response = response or {"message": {"content": "ok"}}
        self._error = error

    async def chat(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        return self._response


def test_ask_model_uses_injected_chat_double() -> None:
    recorded: list[dict[str, Any]] = []

    def fake_chat(messages: Any, **kwargs: Any) -> dict[str, Any]:
        recorded.append({"messages": messages, **kwargs})
        return {"message": {"content": "  Resposta local  "}}

    answer = ask_model(
        "O que é o Lume?",
        system_prompt="Responda em português.",
        chat_fn=fake_chat,
    )

    assert answer == "Resposta local"
    assert recorded[0]["messages"] == [
        {"role": "system", "content": "Responda em português."},
        {"role": "user", "content": "O que é o Lume?"},
    ]
    assert recorded[0]["model"] == DEFAULT_MODEL


def test_chat_with_ollama_disables_thinking_and_sets_temperature() -> None:
    stub = StubOllamaClient({"message": {"content": "Olá!"}})

    response = chat_with_ollama(
        [{"role": "user", "content": "Oi"}],
        model="qwen3:1.7b",
        temperature=0.0,
        client=stub,
    )

    assert response["message"]["content"] == "Olá!"
    assert stub.calls == [
        {
            "model": "qwen3:1.7b",
            "messages": [{"role": "user", "content": "Oi"}],
            "think": False,
            "options": {"temperature": 0.0},
        }
    ]


def test_chat_with_ollama_translates_connection_error() -> None:
    stub = StubOllamaClient(error=httpx.ConnectError("connection refused"))

    with pytest.raises(ModelUnavailableError, match="ollama serve"):
        chat_with_ollama([{"role": "user", "content": "Oi"}], client=stub)


def test_chat_with_ollama_translates_missing_model_error() -> None:
    stub = StubOllamaClient(error=ollama.ResponseError("model 'qwen3:1.7b' not found", 404))

    with pytest.raises(ModelUnavailableError, match=r"ollama pull qwen3:1\.7b"):
        chat_with_ollama([{"role": "user", "content": "Oi"}], client=stub)


@pytest.mark.anyio
async def test_async_chat_with_ollama_passes_think_false_and_handles_errors() -> None:
    stub = AsyncStubOllamaClient({"message": {"content": "Async ok"}})
    response = await async_chat_with_ollama([{"role": "user", "content": "Oi"}], client=stub)

    assert response["message"]["content"] == "Async ok"
    assert stub.calls[0]["think"] is False

    failing = AsyncStubOllamaClient(error=httpx.ConnectError("refused"))
    with pytest.raises(ModelUnavailableError, match="ollama serve"):
        await async_chat_with_ollama([{"role": "user", "content": "Oi"}], client=failing)
