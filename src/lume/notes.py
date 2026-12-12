"""Local Markdown notes operations."""

from pathlib import Path

from lume.errors import NoteAccessError
from lume.schemas import SearchMatch


def list_notes(notes_dir: Path) -> list[str]:
    """Return sorted relative names of Markdown notes inside notes_dir (RN02)."""
    root = notes_dir.resolve()
    if not root.is_dir():
        raise NoteAccessError(f"Notes directory not found: {notes_dir}")

    return sorted(
        path.name for path in root.iterdir() if path.is_file() and path.suffix.lower() == ".md"
    )


def search_notes(notes_dir: Path, query: str) -> list[SearchMatch]:
    """Search notes literally and case-insensitively, sorted by file and line (RN02)."""
    needle = query.strip().casefold()
    if not needle:
        return []

    root = notes_dir.resolve()
    matches: list[SearchMatch] = []
    for note_name in list_notes(root):
        text = (root / note_name).read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if needle in line.casefold():
                matches.append(
                    SearchMatch(note=note_name, line_number=line_number, excerpt=line.strip())
                )
    return matches
