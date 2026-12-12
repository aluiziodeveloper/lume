"""Tests for local Markdown notes operations."""

from pathlib import Path

import pytest

from lume.errors import NoteAccessError
from lume.notes import list_notes, search_notes
from lume.schemas import SearchMatch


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


def test_search_notes_matches_case_insensitively_in_deterministic_order(tmp_path: Path) -> None:
    (tmp_path / "b-sprint.md").write_text("Linha 1\nRevisar MÉTRICAS hoje\n", encoding="utf-8")
    (tmp_path / "a-reuniao.md").write_text("Atualizar métricas até sexta\n", encoding="utf-8")

    matches = search_notes(tmp_path, "métricas")

    assert matches == [
        SearchMatch(
            note="a-reuniao.md",
            line_number=1,
            excerpt="Atualizar métricas até sexta",
        ),
        SearchMatch(
            note="b-sprint.md",
            line_number=2,
            excerpt="Revisar MÉTRICAS hoje",
        ),
    ]


def test_search_notes_returns_empty_list_for_blank_or_unmatched_query(tmp_path: Path) -> None:
    (tmp_path / "nota.md").write_text("Conteúdo normal\n", encoding="utf-8")

    assert search_notes(tmp_path, "   ") == []
    assert search_notes(tmp_path, "inexistente") == []


def test_search_notes_treats_regex_characters_literally(tmp_path: Path) -> None:
    (tmp_path / "nota.md").write_text("Checklist: [x] concluído (100%)\n", encoding="utf-8")

    matches = search_notes(tmp_path, "[x]")

    assert len(matches) == 1
    assert matches[0].line_number == 1
