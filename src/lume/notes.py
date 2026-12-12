"""Local Markdown notes operations."""

from pathlib import Path

from lume.errors import NoteAccessError


def list_notes(notes_dir: Path) -> list[str]:
    """Return sorted relative names of Markdown notes inside notes_dir (RN02)."""
    root = notes_dir.resolve()
    if not root.is_dir():
        raise NoteAccessError(f"Notes directory not found: {notes_dir}")

    return sorted(
        path.name for path in root.iterdir() if path.is_file() and path.suffix.lower() == ".md"
    )
