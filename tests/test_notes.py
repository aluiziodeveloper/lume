"""Tests for local Markdown notes operations and path containment (RN01-RN04)."""

from pathlib import Path

import pytest

from lume.errors import NoteAccessError
from lume.notes import MAX_NOTE_BYTES, add_task, list_notes, read_note, search_notes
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


def test_read_note_reads_valid_markdown_file(tmp_path: Path) -> None:
    (tmp_path / "reuniao.md").write_text("# Reunião\nConteúdo válido\n", encoding="utf-8")

    assert read_note(tmp_path, "reuniao.md") == "# Reunião\nConteúdo válido\n"


def test_read_note_blocks_parent_traversal_and_sibling_prefix(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    sibling_dir = tmp_path / "notes-extra"
    notes_dir.mkdir()
    sibling_dir.mkdir()
    (tmp_path / "segredo.md").write_text("confidencial\n", encoding="utf-8")
    (sibling_dir / "outro.md").write_text("vizinho\n", encoding="utf-8")

    with pytest.raises(NoteAccessError, match="escapes the notes directory"):
        read_note(notes_dir, "../segredo.md")

    with pytest.raises(NoteAccessError, match="escapes the notes directory"):
        read_note(notes_dir, "../notes-extra/outro.md")


def test_read_note_blocks_absolute_paths_symlinks_and_non_markdown(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("segredo externo\n", encoding="utf-8")
    (notes_dir / "link.md").symlink_to(outside)
    (notes_dir / ".env").write_text("SECRET=123\n", encoding="utf-8")

    with pytest.raises(NoteAccessError, match="Absolute note paths"):
        read_note(notes_dir, str(outside))

    with pytest.raises(NoteAccessError, match="escapes the notes directory"):
        read_note(notes_dir, "link.md")

    with pytest.raises(NoteAccessError, match=r"Only \.md files"):
        read_note(notes_dir, ".env")


def test_read_note_blocks_missing_and_oversized_files(tmp_path: Path) -> None:
    (tmp_path / "grande.md").write_text("a" * (MAX_NOTE_BYTES + 1), encoding="utf-8")

    with pytest.raises(NoteAccessError, match="Note not found"):
        read_note(tmp_path, "nao-existe.md")

    with pytest.raises(NoteAccessError, match="maximum allowed size"):
        read_note(tmp_path, "grande.md")


def test_add_task_creates_and_appends_to_tasks_file(tmp_path: Path) -> None:
    first = add_task(tmp_path, "Revisar servidor MCP")
    second = add_task(tmp_path, "Publicar repositório")

    assert "Revisar servidor MCP" in first
    assert "Publicar repositório" in second
    assert (tmp_path / "tarefas.md").read_text(encoding="utf-8") == (
        "# Tarefas\n\n- [ ] Revisar servidor MCP\n- [ ] Publicar repositório\n"
    )


def test_add_task_rejects_blank_or_multiline_titles(tmp_path: Path) -> None:
    with pytest.raises(NoteAccessError, match="must not be empty"):
        add_task(tmp_path, "   ")

    with pytest.raises(NoteAccessError, match="single line"):
        add_task(tmp_path, "Tarefa 1\n- [ ] Tarefa injetada")
