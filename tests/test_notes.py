"""Tests for local Markdown notes operations."""

from pathlib import Path

import pytest

from lume.errors import NoteAccessError
from lume.notes import list_notes


def test_list_notes_returns_sorted_markdown_files(tmp_path: Path) -> None:
    (tmp_path / "zebra.md").write_text("# Zebra\n", encoding="utf-8")
    (tmp_path / "alpha.md").write_text("# Alpha\n", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("ignore me\n", encoding="utf-8")
    (tmp_path / "subdir").mkdir()

    assert list_notes(tmp_path) == ["alpha.md", "zebra.md"]


def test_list_notes_returns_empty_list_for_empty_directory(tmp_path: Path) -> None:
    assert list_notes(tmp_path) == []


def test_list_notes_raises_when_directory_does_not_exist(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"

    with pytest.raises(NoteAccessError, match="Notes directory not found"):
        list_notes(missing)
