"""Local Markdown notes operations with path containment (RN01-RN04)."""

from pathlib import Path

from lume.errors import NoteAccessError
from lume.schemas import SearchMatch

MAX_NOTE_BYTES = 64 * 1024
TASKS_FILE = "tarefas.md"


def _require_notes_root(notes_dir: Path) -> Path:
    root = notes_dir.resolve()
    if not root.is_dir():
        raise NoteAccessError(f"Notes directory not found: {notes_dir}")
    return root


def resolve_note_path(notes_dir: Path, name: str) -> Path:
    """Resolve a Markdown note path strictly inside notes_dir (RN01)."""
    root = _require_notes_root(notes_dir)
    raw = name.strip()
    if not raw:
        raise NoteAccessError("Note name must not be empty.")

    requested = Path(raw)
    if requested.is_absolute():
        raise NoteAccessError(f"Absolute note paths are not allowed: {name}")

    candidate = (root / requested).resolve()
    if not candidate.is_relative_to(root):
        raise NoteAccessError(f"Note path escapes the notes directory: {name}")
    if candidate.suffix.lower() != ".md":
        raise NoteAccessError(f"Only .md files are allowed inside notes: {name}")
    return candidate


def list_notes(notes_dir: Path) -> list[str]:
    """Return sorted relative names of Markdown notes inside notes_dir (RN02)."""
    root = _require_notes_root(notes_dir)
    return sorted(
        path.name for path in root.iterdir() if path.is_file() and path.suffix.lower() == ".md"
    )


def search_notes(notes_dir: Path, query: str) -> list[SearchMatch]:
    """Search notes literally and case-insensitively, sorted by file and line (RN02)."""
    needle = query.strip().casefold()
    if not needle:
        return []

    root = _require_notes_root(notes_dir)
    matches: list[SearchMatch] = []
    for note_name in list_notes(root):
        text = (root / note_name).read_text(encoding="utf-8")
        for line_number, line in enumerate(text.splitlines(), start=1):
            if needle in line.casefold():
                matches.append(
                    SearchMatch(note=note_name, line_number=line_number, excerpt=line.strip())
                )
    return matches


def read_note(notes_dir: Path, name: str) -> str:
    """Read a Markdown note inside notes_dir within the 64 KiB limit (RN01, RN04)."""
    path = resolve_note_path(notes_dir, name)
    if not path.is_file():
        raise NoteAccessError(f"Note not found: {name}")

    size = path.stat().st_size
    if size > MAX_NOTE_BYTES:
        raise NoteAccessError(
            f"Note '{name}' exceeds the maximum allowed size of {MAX_NOTE_BYTES} bytes."
        )
    return path.read_text(encoding="utf-8")


def add_task(notes_dir: Path, title: str) -> str:
    """Append a single-line task to tarefas.md inside notes_dir (RN03)."""
    if "\n" in title or "\r" in title:
        raise NoteAccessError("Task title must be a single line without line breaks.")

    clean_title = title.strip()
    if not clean_title:
        raise NoteAccessError("Task title must not be empty.")

    tasks_path = resolve_note_path(notes_dir, TASKS_FILE)
    if not tasks_path.exists():
        tasks_path.write_text(f"# Tarefas\n\n- [ ] {clean_title}\n", encoding="utf-8")
    else:
        existing = tasks_path.read_text(encoding="utf-8")
        separator = "" if not existing or existing.endswith("\n") else "\n"
        tasks_path.write_text(f"{existing}{separator}- [ ] {clean_title}\n", encoding="utf-8")
    return f"Tarefa registrada em {TASKS_FILE}: {clean_title}"
