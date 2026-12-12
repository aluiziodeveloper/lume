"""Domain exceptions for Lume."""


class LumeError(Exception):
    """Base exception for all predictable errors in Lume."""


class NoteAccessError(LumeError):
    """Raised when a note or notes directory cannot be safely accessed."""


class ModelUnavailableError(LumeError):
    """Raised when the local Ollama server or model cannot be reached."""


class StructuredOutputError(LumeError):
    """Raised when the model output violates the expected Pydantic schema."""
