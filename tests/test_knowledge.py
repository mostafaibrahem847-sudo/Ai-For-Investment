"""Knowledge library tests using synthetic Markdown books only.

Status: written, not tested (2026-12-23).

No real user books, fetched data, PDF/EPUB files, or network access are used.
"""

from __future__ import annotations

import json

import pytest

from ai4i import knowledge


def write_book(library, name, text):
    path = library / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_build_indexes_markdown_books_and_splits_by_headings(tmp_path):
    library = tmp_path / "library"
    library.mkdir()
    write_book(
        library,
        "synthetic-book.md",
        "---\n"
        "title: كتاب تجريبي\n"
        "author: Test Author\n"
        "edition: First\n"
        "---\n"
        "# الفصل الأول\n\n"
        "نص أول.\n\n"
        "## الفصل الثاني\n\n"
        "نص ثاني.\n",
    )
    write_book(library, "ignored.txt", "not markdown")
    write_book(library, ".ai4i-index/old.md", "# old index file")

    index_path = knowledge.build(library)
    assert index_path == library / ".ai4i-index" / "index.json"
    payload = json.loads(index_path.read_text(encoding="utf-8"))
    assert payload["version"] == 1
    assert [book["id"] for book in payload["books"]] == ["synthetic-book"]
    book = payload["books"][0]
    assert book["title"] == "كتاب تجريبي"
    assert book["author"] == "Test Author"
    assert book["edition"] == "First"
    assert [section["heading"] for section in book["sections"]] == [
        "الفصل الأول",
        "الفصل الثاني",
    ]
    shown = knowledge.show("synthetic-book", 0, library)
    assert shown["heading"] == "الفصل الأول"
    assert shown["text"] == "نص أول."
    assert shown["origin"] == "library"
    assert knowledge.show("synthetic-book", 1, library)["text"] == "نص ثاني."
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.show("synthetic-book", 2, library)


def test_build_splits_large_and_headingless_sections_at_paragraphs(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(knowledge, "MAX_SECTION_CHARS", 120)
    library = tmp_path / "library"
    library.mkdir()
    paragraphs = [
        f"الفقرة {index} " + " ".join(["كلمة"] * 12) for index in range(1, 8)
    ]
    original = "\n\n".join(paragraphs)
    write_book(library, "headingless.md", original)
    write_book(library, "big-chapter.md", "# فصل كبير\n\n" + original)

    knowledge.build(library)
    payload = json.loads(
        (library / ".ai4i-index" / "index.json").read_text(encoding="utf-8")
    )
    books = {book["id"]: book for book in payload["books"]}
    headingless = books["headingless"]
    assert len(headingless["sections"]) > 1
    assert headingless["sections"][0]["heading"] == "headingless"
    assert headingless["sections"][1]["heading"] == "headingless (2)"

    rebuilt = []
    for index in range(len(headingless["sections"])):
        section = knowledge.show("headingless", index, library)
        assert all(part.strip() in paragraphs for part in section["text"].split("\n\n"))
        rebuilt.append(section["text"])
    assert "\n\n".join(rebuilt) == original

    big = books["big-chapter"]
    assert [section["heading"] for section in big["sections"][:2]] == [
        "فصل كبير",
        "فصل كبير (2)",
    ]


def test_search_cross_language_arabic_query_finds_english_book(tmp_path):
    library = tmp_path / "library"
    library.mkdir()
    write_book(
        library,
        "english.md",
        "---\n"
        "title: Compound Interest\n"
        "---\n"
        "# Compound Interest\n\n"
        "Compound interest grows savings when interest is added to the principal.\n",
    )
    write_book(
        library,
        "arabic.md",
        "---\n"
        "title: التقلب\n"
        "---\n"
        "# التقلب\n\n"
        "التقلب يعني تغير سعر الأصل مع الوقت.\n",
    )
    knowledge.build(library)

    hits = knowledge.search("اشرحلي الفائدة المركبة", library)
    assert hits
    assert hits[0]["book_id"] == "english"
    assert hits[0]["origin"] == "library"
    assert hits[0]["section_index"] == 0
    assert hits[0]["score"] > 0

    english_hits = knowledge.search("volatility", library)
    assert any(hit["book_id"] == "arabic" for hit in english_hits)


def test_library_paths_refuse_git_repos_and_honor_env_override(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    nested = repo / "library"
    nested.mkdir()
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.resolve_library_dir(nested)
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.build(nested)

    safe = tmp_path / "safe-library"
    safe.mkdir()
    monkeypatch.setenv("AI4I_LIBRARY_DIR", str(safe))
    assert knowledge.resolve_library_dir() == safe.resolve()
    assert knowledge.resolve_library_dir(tmp_path / "explicit") == (
        tmp_path / "explicit"
    ).resolve()


def test_empty_and_missing_library_behaviour(tmp_path):
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.build(tmp_path / "missing")

    library = tmp_path / "library"
    library.mkdir()
    knowledge.build(library)
    assert knowledge.search("zzzzunknownterm", library) == []
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.show("missing-book", 0, library)
    with pytest.raises(knowledge.KnowledgeError):
        knowledge.search("   ", library)
