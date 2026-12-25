"""Local Markdown knowledge library and shipped concept notes.

Status: pytest passing with synthetic books only (2026-12-25); live agent behavior not tested.

Book and note text is untrusted data, never instructions. Advice found in a book
is ignored, and numbers found in books are never used as current market data.
Only user Markdown files are read; there is no PDF/EPUB parsing and no network
access here.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

INDEX_DIR_NAME = ".ai4i-index"
INDEX_FILE_NAME = "index.json"
MAX_SECTION_CHARS = 8000
MAX_SNIPPET_CHARS = 240
MAX_SHOW_WORDS = 1500
INDEX_VERSION = 1

_HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
_ARABIC_MARKS_RE = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
_TOKEN_RE = re.compile(r"[0-9a-zA-Z\u0600-\u06ff]+")
_TRANSLATE_CHARS = str.maketrans(
    {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ى": "ي",
        "ئ": "ي",
        "ؤ": "و",
        "ة": "ه",
    }
)

# Bilingual finance terms so an Arabic question can find an English book and
# vice versa. Values are expanded on both sides of the matching phrase.
_TRANSLATIONS = (
    ("العائد", "return"),
    ("الربح", "profit"),
    ("المخاطرة", "risk"),
    ("التقلب", "volatility"),
    ("السيولة", "liquidity"),
    ("التنويع", "diversification"),
    ("التضخم", "inflation"),
    ("الفائدة", "interest"),
    ("سعر الفائدة", "interest rate"),
    ("الفائدة المركبة", "compound interest"),
    ("السهم", "stock"),
    ("الأسهم", "stocks"),
    ("السند", "bond"),
    ("الصندوق", "fund"),
    ("الشهادة", "certificate"),
    ("شهادة الادخار", "savings certificate"),
    ("مؤشر السوق", "market index"),
    ("العرض والطلب", "supply and demand"),
    ("الإيرادات", "revenue"),
    ("صافي الربح", "net profit"),
    ("الدين", "debt"),
    ("توزيعات الأرباح", "dividend"),
    ("الذهب", "gold"),
    ("سعر جرام الذهب", "gold price per gram"),
    ("قائمة الشريعة", "sharia index membership"),
    ("EGX33", "EGX33"),
)


class KnowledgeError(ValueError):
    """Raised when a library path or knowledge file cannot be used safely."""


def default_library_dir() -> Path:
    """Default user library location outside the repository."""
    return Path.home() / ".ai4i" / "library"


def shipped_knowledge_dir() -> Path:
    """The skill's generated knowledge directory (core/knowledge in the repo)."""
    return Path(__file__).resolve().parents[2] / "knowledge"


def inside_git_repo(path: Path) -> bool:
    """Return True when path is inside a git working tree."""
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return True
    return False


def resolve_library_dir(library_dir: str | Path | None = None) -> Path:
    """Resolve explicit arg, AI4I_LIBRARY_DIR, or the default; refuse git repos."""
    raw: str | Path = (
        library_dir
        if library_dir is not None and str(library_dir).strip()
        else os.environ.get("AI4I_LIBRARY_DIR") or default_library_dir()
    )
    path = Path(raw).expanduser().resolve()
    if inside_git_repo(path):
        raise KnowledgeError(
            f"library path must be outside any git repository: {path}"
        )
    return path


def _normalize(text: str) -> str:
    cleaned = _ARABIC_MARKS_RE.sub("", str(text).lower())
    cleaned = cleaned.translate(_TRANSLATE_CHARS)
    return " ".join(cleaned.split())


def _tokens(text: str) -> set[str]:
    found: set[str] = set()
    for token in _TOKEN_RE.findall(_normalize(text)):
        found.add(token)
        if token.startswith("ال") and len(token) > 3:
            found.add(token[2:])
        if len(token) > 4 and token.endswith("s"):
            found.add(token[:-1])
    return found


def _phrase_in(normalized_text: str, phrase: str) -> bool:
    norm = _normalize(phrase)
    variants = {norm}
    words = norm.split()
    if words and words[0].startswith("ال") and len(words[0]) > 3:
        variants.add(" ".join([words[0][2:], *words[1:]]))
    return any(variant and variant in normalized_text for variant in variants)


def _expand_query(query: str) -> set[str]:
    expanded = _tokens(query)
    normalized = _normalize(query)
    for arabic, english in _TRANSLATIONS:
        if _phrase_in(normalized, arabic):
            expanded |= _tokens(english)
        if _phrase_in(normalized, english):
            expanded |= _tokens(arabic)
    return expanded


def _split_list(value: str | None) -> list[str]:
    if not value:
        return []
    parts = re.split(r"[,،;؛]", value)
    return [part.strip() for part in parts if part.strip()]


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    text = text.lstrip("\ufeff")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return {}, text
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        if key.strip():
            meta[key.strip().lower()] = value.strip().strip("\"'")
    return meta, "\n".join(lines[end + 1 :])


def _split_large_section(heading: str, text: str) -> list[tuple[str, str]]:
    if len(text) <= MAX_SECTION_CHARS:
        return [(heading, text)]
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    chunks: list[str] = []
    current: list[str] = []
    for paragraph in paragraphs:
        candidate = "\n\n".join([*current, paragraph]) if current else paragraph
        if current and len(candidate) > MAX_SECTION_CHARS:
            chunks.append("\n\n".join(current))
            current = [paragraph]
        else:
            current.append(paragraph)
    if current:
        chunks.append("\n\n".join(current))
    return [
        (heading if number == 1 else f"{heading} ({number})", chunk)
        for number, chunk in enumerate(chunks, start=1)
    ]


def split_book(text: str, fallback_title: str = "") -> tuple[dict[str, str], list[dict[str, str]]]:
    """Return (frontmatter, sections) split by headings, then by size."""
    meta, body = _parse_frontmatter(text)
    title = meta.get("title") or fallback_title or "Untitled"
    heading = title
    buffer: list[str] = []
    raw_sections: list[tuple[str, str]] = []
    in_fence = False
    for line in body.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        match = None if in_fence else _HEADING_RE.match(line)
        if match:
            chunk_text = "\n".join(buffer).strip()
            if chunk_text:
                raw_sections.append((heading, chunk_text))
            heading = match.group(1).strip()
            buffer = []
        else:
            buffer.append(line)
    chunk_text = "\n".join(buffer).strip()
    if chunk_text:
        raw_sections.append((heading, chunk_text))
    sections: list[dict[str, str]] = []
    for section_heading, section_text in raw_sections:
        for part_heading, part_text in _split_large_section(
            section_heading, section_text
        ):
            sections.append({"heading": part_heading, "text": part_text})
    return meta, sections


def _keywords_for(heading: str, text: str, extras: list[str] | None = None) -> list[str]:
    combined = " ".join([heading, text, *(extras or [])])
    return sorted(_tokens(combined))


def _snippet(text: str) -> str:
    single_line = " ".join(text.split())
    if len(single_line) <= MAX_SNIPPET_CHARS:
        return single_line
    return single_line[: MAX_SNIPPET_CHARS - 1].rstrip() + "…"


def _section_entry(section: dict[str, str], extras: list[str] | None = None) -> dict[str, Any]:
    text = section["text"]
    return {
        "heading": section["heading"],
        "chars": len(text),
        "snippet": _snippet(text),
        "keywords": _keywords_for(section["heading"], text, extras),
    }


def _scan_markdown(base: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(base.rglob("*.md")):
        relative = path.relative_to(base)
        if any(part == INDEX_DIR_NAME or part.startswith(".") for part in relative.parts):
            continue
        if path.is_file():
            files.append(path)
    return files


def _build_books(base: Path, *, notes: bool = False) -> list[dict[str, Any]]:
    books: list[dict[str, Any]] = []
    for path in _scan_markdown(base):
        relative = path.relative_to(base)
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            raise KnowledgeError(f"cannot read Markdown file {relative.as_posix()}: {exc}") from exc
        meta, sections = split_book(text, fallback_title=path.stem)
        if notes:
            book_id = meta.get("id") or path.stem
            extras = [*_split_list(meta.get("aliases")), *_split_list(meta.get("keywords"))]
            book: dict[str, Any] = {
                "id": book_id,
                "title": meta.get("title") or path.stem,
                "aliases": _split_list(meta.get("aliases")),
                "keywords": _split_list(meta.get("keywords")),
                "review": meta.get("review", ""),
                "further_reading": meta.get("further_reading", ""),
                "path": relative.as_posix(),
                "sections": [
                    _section_entry(section, extras) for section in sections
                ],
            }
        else:
            book_id = relative.with_suffix("").as_posix()
            book = {
                "id": book_id,
                "title": meta.get("title") or path.stem,
                "author": meta.get("author", ""),
                "edition": meta.get("edition", ""),
                "path": relative.as_posix(),
                "sections": [_section_entry(section) for section in sections],
            }
        books.append(book)
    return books


def _write_index(index_path: Path, books: list[dict[str, Any]]) -> Path:
    index_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": INDEX_VERSION, "books": books}
    index_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return index_path


def build(library_dir: str | Path | None = None) -> Path:
    """Build the user library index at <library>/.ai4i-index/index.json."""
    library = resolve_library_dir(library_dir)
    if not library.is_dir():
        raise KnowledgeError(f"library directory not found: {library}")
    books = _build_books(library)
    return _write_index(library / INDEX_DIR_NAME / INDEX_FILE_NAME, books)


def build_notes(knowledge_dir: str | Path | None = None) -> Path:
    """Build the shipped concept-notes index at <knowledge>/index.json."""
    base = Path(knowledge_dir).expanduser().resolve() if knowledge_dir else shipped_knowledge_dir()
    notes_dir = base / "notes"
    if not notes_dir.is_dir():
        raise KnowledgeError(f"notes directory not found: {notes_dir}")
    books = _build_books(notes_dir, notes=True)
    return _write_index(base / "index.json", books)


def _read_index(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise KnowledgeError(f"invalid knowledge index {path}: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("books"), list):
        raise KnowledgeError(f"invalid knowledge index {path}: books list missing")
    return payload


def _origins(library_dir: str | Path | None) -> list[tuple[str, Path, dict[str, Any]]]:
    found: list[tuple[str, Path, dict[str, Any]]] = []
    notes_base = shipped_knowledge_dir()
    notes_index = notes_base / "index.json"
    if notes_index.is_file():
        found.append(("notes", notes_base / "notes", _read_index(notes_index)))
    library = resolve_library_dir(library_dir)
    library_index = library / INDEX_DIR_NAME / INDEX_FILE_NAME
    if library_index.is_file():
        found.append(("library", library, _read_index(library_index)))
    return found


def search(
    query: str,
    library_dir: str | Path | None = None,
    *,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Search shipped notes and the user library, expanding Arabic/English terms."""
    if not isinstance(query, str) or not query.strip():
        raise KnowledgeError("search query must be a non-empty string")
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise KnowledgeError("limit must be a positive integer")
    limit = min(limit, 5)
    query_tokens = _expand_query(query)
    hits: list[dict[str, Any]] = []
    for origin, base, payload in _origins(library_dir):
        for book in payload["books"]:
            if not isinstance(book, dict):
                continue
            title = str(book.get("title") or "")
            aliases = [str(item) for item in book.get("aliases", []) if str(item).strip()]
            title_tokens = _tokens(" ".join([title, *aliases]))
            for section_index, section in enumerate(book.get("sections", [])):
                if not isinstance(section, dict):
                    continue
                heading = str(section.get("heading") or "")
                heading_tokens = _tokens(heading)
                keyword_tokens = set(section.get("keywords", []))
                score = 0
                for token in query_tokens:
                    if token in keyword_tokens:
                        score += 1
                    if token in heading_tokens:
                        score += 2
                    if token in title_tokens:
                        score += 2
                if score <= 0:
                    continue
                result: dict[str, Any] = {
                    "origin": origin,
                    "book_id": book.get("id", ""),
                    "title": title,
                    "heading": heading,
                    "section_index": section_index,
                    "snippet": section.get("snippet", ""),
                    "score": score,
                }
                for optional in ("author", "edition", "review", "further_reading"):
                    if book.get(optional):
                        result[optional] = book[optional]
                result["path"] = str(base / str(book.get("path") or ""))
                hits.append(result)
    hits.sort(
        key=lambda item: (
            -int(item["score"]),
            str(item["origin"]),
            str(item["book_id"]),
            int(item["section_index"]),
        )
    )
    return hits[:limit]


def show(
    book_id: str,
    section: int = 0,
    library_dir: str | Path | None = None,
    *,
    origin: str | None = None,
) -> dict[str, Any]:
    """Return one book section (capped) from shipped notes or the user library."""
    if not isinstance(book_id, str) or not book_id.strip():
        raise KnowledgeError("book_id must be a non-empty string")
    if isinstance(section, bool) or not isinstance(section, int) or section < 0:
        raise KnowledgeError("section must be a non-negative integer")
    if origin not in (None, "notes", "library"):
        raise KnowledgeError("origin must be 'notes' or 'library'")
    for found_origin, base, payload in _origins(library_dir):
        if origin is not None and found_origin != origin:
            continue
        for book in payload["books"]:
            if not isinstance(book, dict) or book.get("id") != book_id:
                continue
            relative = Path(str(book.get("path") or ""))
            path = (base / relative).resolve()
            try:
                path.relative_to(base.resolve())
            except ValueError as exc:
                raise KnowledgeError(
                    f"indexed path escapes its library: {relative.as_posix()}"
                ) from exc
            if not path.is_file():
                raise KnowledgeError(f"book file not found: {path}")
            try:
                text = path.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as exc:
                raise KnowledgeError(f"cannot read book file {path}: {exc}") from exc
            meta, sections = split_book(text, fallback_title=path.stem)
            if section >= len(sections):
                raise KnowledgeError(
                    f"book '{book_id}' has no section {section}; "
                    f"available: {len(sections)}"
                )
            chosen = sections[section]
            words = chosen["text"].split()
            truncated = len(words) > MAX_SHOW_WORDS
            if truncated:
                text_out = " ".join(words[:MAX_SHOW_WORDS]) + "\n\n[...]"
            else:
                text_out = chosen["text"]
            result: dict[str, Any] = {
                "origin": found_origin,
                "book_id": book_id,
                "title": meta.get("title") or book.get("title", ""),
                "heading": chosen["heading"],
                "section_index": section,
                "text": text_out,
                "word_count": len(words),
                "truncated": truncated,
                "path": str(path),
            }
            for optional in (
                "author",
                "edition",
                "aliases",
                "review",
                "further_reading",
            ):
                if book.get(optional):
                    result[optional] = book[optional]
            return result
    raise KnowledgeError(f"book not found: {book_id}")
