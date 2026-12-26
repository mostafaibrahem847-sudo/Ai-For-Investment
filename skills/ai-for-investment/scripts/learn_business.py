#!/usr/bin/env python3
"""Validate a business curriculum JSON and render a self-contained learning page.

Status: pytest passing; quiz, unlock, and skip flows exercised and viewed in installed Chrome (2026-12-26); blocked-storage fallback covered by Playwright test.

Usage:
    python scripts/learn_business.py --data curriculum.json --out <workspace>/learn-business.html

The generated page is offline (inline CSS/JS, no external resources), Arabic RTL,
with clickable lesson diagrams, 3-5 quiz questions per lesson, level unlock by
quiz score with a skip option, and browser-saved progress with a storage-less
fallback. Content is original educational draft marked needs-human-review.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html import escape
from pathlib import Path
from string import Template
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ai4i.report_package import inside_git_repo

ASSETS_DIR = SCRIPTS_DIR.parent / "assets"
REFERENCES_DIR = SCRIPTS_DIR.parent / "references"
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MIN_QUIZ_QUESTIONS = 3
MAX_QUIZ_QUESTIONS = 5


class LearnBusinessError(ValueError):
    """Raised when the curriculum is invalid or output is unsafe."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def _esc(value: Any) -> str:
    return escape(str(value), quote=True)


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _proper_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _id_errors(value: Any, where: str) -> list[str]:
    if not _non_empty_str(value):
        return [f"{where} is required"]
    if not ID_RE.fullmatch(value):
        return [f"{where} must use lowercase letters, digits, and hyphens"]
    return []


def _validate_quiz(
    quiz: Any, where: str, lesson_id: str
) -> list[str]:
    if not isinstance(quiz, list):
        return [f"{where} must be a list"]
    errors: list[str] = []
    if not MIN_QUIZ_QUESTIONS <= len(quiz) <= MAX_QUIZ_QUESTIONS:
        errors.append(
            f"{where} must have {MIN_QUIZ_QUESTIONS}-{MAX_QUIZ_QUESTIONS} questions"
        )
    seen_ids: set[str] = set()
    for index, question in enumerate(quiz):
        qwhere = f"{where}[{index}]"
        if not isinstance(question, dict):
            errors.append(f"{qwhere} must be an object")
            continue
        qid = question.get("id")
        errors.extend(_id_errors(qid, f"{qwhere}.id"))
        if _non_empty_str(qid):
            if qid in seen_ids:
                errors.append(f"{qwhere}.id '{qid}' is duplicated in lesson {lesson_id}")
            seen_ids.add(qid)
        if not _non_empty_str(question.get("question")):
            errors.append(f"{qwhere}.question is required")
        options = question.get("options")
        if not isinstance(options, list) or len(options) < 2:
            errors.append(f"{qwhere}.options must be a list of at least two choices")
        else:
            if not all(_non_empty_str(option) for option in options):
                errors.append(f"{qwhere}.options must contain non-empty strings")
            answer = question.get("answer")
            if not _proper_int(answer) or not 0 <= answer < len(options):
                errors.append(f"{qwhere}.answer must be a valid option index")
        if not _non_empty_str(question.get("explanation")):
            errors.append(f"{qwhere}.explanation is required")
    return errors


def _validate_diagram(diagram: Any, where: str) -> list[str]:
    if not isinstance(diagram, dict):
        return [f"{where} must be an object"]
    errors: list[str] = []
    if not _non_empty_str(diagram.get("title")):
        errors.append(f"{where}.title is required")
    if diagram.get("hypothetical") is not True:
        errors.append(f"{where}.hypothetical must be true")
    nodes = diagram.get("nodes")
    node_ids: set[str] = set()
    if not isinstance(nodes, list) or len(nodes) < 2:
        errors.append(f"{where}.nodes must have at least two nodes")
    else:
        for index, node in enumerate(nodes):
            nwhere = f"{where}.nodes[{index}]"
            if not isinstance(node, dict):
                errors.append(f"{nwhere} must be an object")
                continue
            node_id = node.get("id")
            errors.extend(_id_errors(node_id, f"{nwhere}.id"))
            if _non_empty_str(node_id):
                if node_id in node_ids:
                    errors.append(f"{nwhere}.id '{node_id}' is duplicated")
                node_ids.add(node_id)
            if not _non_empty_str(node.get("label")):
                errors.append(f"{nwhere}.label is required")
            if "detail" in node and not _non_empty_str(node.get("detail")):
                errors.append(f"{nwhere}.detail must be a non-empty string")
    edges = diagram.get("edges")
    if edges is not None:
        if not isinstance(edges, list):
            errors.append(f"{where}.edges must be a list")
        else:
            for index, edge in enumerate(edges):
                ewhere = f"{where}.edges[{index}]"
                if not isinstance(edge, dict):
                    errors.append(f"{ewhere} must be an object")
                    continue
                for side in ("from", "to"):
                    target = edge.get(side)
                    if not _non_empty_str(target) or target not in node_ids:
                        errors.append(f"{ewhere}.{side} must be one of the node ids")
                if "label" in edge and not _non_empty_str(edge.get("label")):
                    errors.append(f"{ewhere}.label must be a non-empty string")
    return errors


def _validate_lesson(lesson: Any, where: str) -> list[str]:
    if not isinstance(lesson, dict):
        return [f"{where} must be an object"]
    errors: list[str] = []
    lesson_id = lesson.get("id")
    errors.extend(_id_errors(lesson_id, f"{where}.id"))
    if not _non_empty_str(lesson.get("title")):
        errors.append(f"{where}.title is required")
    if lesson.get("needs_human_review") is not True:
        errors.append(f"{where}.needs_human_review must be true")
    explanation = lesson.get("explanation")
    if (
        not isinstance(explanation, list)
        or not explanation
        or not all(_non_empty_str(part) for part in explanation)
    ):
        errors.append(f"{where}.explanation must be a non-empty list of paragraphs")
    errors.extend(_validate_diagram(lesson.get("diagram"), f"{where}.diagram"))
    if not _non_empty_str(lesson.get("example")):
        errors.append(f"{where}.example is required")
    errors.extend(
        _validate_quiz(
            lesson.get("quiz"), f"{where}.quiz", str(lesson_id or where)
        )
    )
    reading = lesson.get("further_reading")
    if (
        not isinstance(reading, list)
        or not reading
        or not all(_non_empty_str(item) for item in reading)
    ):
        errors.append(f"{where}.further_reading must be a non-empty list")
    return errors


def validate_curriculum(payload: Any) -> None:
    """Raise LearnBusinessError listing every curriculum problem."""
    if not isinstance(payload, dict):
        raise LearnBusinessError(["curriculum must be an object"])
    errors: list[str] = []
    if not _non_empty_str(payload.get("title")):
        errors.append("title is required")
    if not _non_empty_str(payload.get("description")):
        errors.append("description is required")
    version = payload.get("version")
    if not _proper_int(version) or version < 1:
        errors.append("version must be a positive integer")
    pass_score = payload.get("pass_score")
    if not _proper_int(pass_score) or not 1 <= pass_score <= 100:
        errors.append("pass_score must be an integer from 1 to 100")
    if not _non_empty_str(payload.get("pass_note")):
        errors.append("pass_note is required")
    if payload.get("needs_human_review") is not True:
        errors.append("needs_human_review must be true")
    levels = payload.get("levels")
    if not isinstance(levels, list) or not levels:
        errors.append("levels must be a non-empty list")
    else:
        level_ids: set[str] = set()
        lesson_ids: set[str] = set()
        for index, level in enumerate(levels):
            where = f"levels[{index}]"
            if not isinstance(level, dict):
                errors.append(f"{where} must be an object")
                continue
            level_id = level.get("id")
            errors.extend(_id_errors(level_id, f"{where}.id"))
            if _non_empty_str(level_id):
                if level_id in level_ids:
                    errors.append(f"{where}.id '{level_id}' is duplicated")
                level_ids.add(level_id)
            if not _non_empty_str(level.get("title")):
                errors.append(f"{where}.title is required")
            if not _non_empty_str(level.get("description")):
                errors.append(f"{where}.description is required")
            lessons = level.get("lessons")
            if not isinstance(lessons, list) or not lessons:
                errors.append(f"{where}.lessons must be a non-empty list")
                continue
            for lesson_index, lesson in enumerate(lessons):
                lwhere = f"{where}.lessons[{lesson_index}]"
                errors.extend(_validate_lesson(lesson, lwhere))
                if isinstance(lesson, dict) and _non_empty_str(lesson.get("id")):
                    if lesson["id"] in lesson_ids:
                        errors.append(f"{lwhere}.id '{lesson['id']}' is duplicated")
                    lesson_ids.add(lesson["id"])
    if errors:
        raise LearnBusinessError(errors)


def load_curriculum(path: str | Path) -> dict[str, Any]:
    """Read and validate a curriculum JSON file."""
    source = Path(path).expanduser().resolve()
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LearnBusinessError([f"cannot read curriculum {source}: {exc}"]) from exc
    validate_curriculum(payload)
    return payload


def _render_diagram(diagram: dict[str, Any], lesson_id: str) -> str:
    labels = {node["id"]: node["label"] for node in diagram["nodes"]}
    nodes = "".join(
        f'<button type="button" class="diagram-node" '
        f'data-node-id="{_esc(node["id"])}" '
        f'data-node-label="{_esc(node["label"])}" '
        f'data-node-detail="{_esc(node.get("detail", ""))}">'
        f'{_esc(node["label"])}</button>'
        for node in diagram["nodes"]
    )
    edges = diagram.get("edges") or []
    edge_items = "".join(
        f"<li>{(str(_esc(edge['label'])) + ': ') if edge.get('label') else ''}"
        f"{_esc(labels[edge['from']])} إلى {_esc(labels[edge['to']])}</li>"
        for edge in edges
    )
    edges_html = (
        f'<ul class="diagram-edges">{edge_items}</ul>' if edge_items else ""
    )
    return (
        f'<figure class="lesson-diagram" data-diagram-id="diagram-{_esc(lesson_id)}">'
        f'<figcaption class="diagram-title"><strong>{_esc(diagram["title"])}</strong> '
        '<span class="hypothetical">مثال افتراضي</span></figcaption>'
        '<div class="diagram-nodes" role="group" '
        f'aria-label="عقد الرسم التوضيحي: {_esc(diagram["title"])}">{nodes}</div>'
        f"{edges_html}"
        '<div class="diagram-detail" role="status" aria-live="polite">'
        "اضغط على أي مربع تشوف شرحه.</div>"
        "</figure>"
    )


def _render_quiz(lesson: dict[str, Any]) -> str:
    lesson_id = lesson["id"]
    blocks: list[str] = []
    for index, question in enumerate(lesson["quiz"], start=1):
        qid = question["id"]
        name = f"quiz-{lesson_id}-{qid}"
        correct = question["answer"]
        options = "".join(
            f'<label class="quiz-option">'
            f'<input type="radio" name="{_esc(name)}" value="{opt_index}" '
            f'data-correct="{"true" if opt_index == correct else "false"}">'
            f"<span>{_esc(option)}</span></label>"
            for opt_index, option in enumerate(question["options"])
        )
        blocks.append(
            f'<fieldset class="quiz-question" data-question-id="{_esc(qid)}">'
            f"<legend>{index}. {_esc(question['question'])}</legend>"
            f"{options}"
            f'<p class="quiz-explanation" data-explanation-for="{_esc(qid)}" hidden>'
            f"{_esc(question['explanation'])}</p>"
            "</fieldset>"
        )
    return (
        f'<form class="lesson-quiz" data-lesson-id="{_esc(lesson_id)}" novalidate>'
        f"<h4>كويز سريع ({len(lesson['quiz'])} أسئلة)</h4>"
        + "".join(blocks)
        + f'<button type="submit" class="quiz-submit">صحّح الإجابات</button>'
        '<p class="quiz-result" role="status" aria-live="polite"></p>'
        "</form>"
    )


def _render_lesson(lesson: dict[str, Any]) -> str:
    explanation = "".join(
        f"<p>{_esc(paragraph)}</p>" for paragraph in lesson["explanation"]
    )
    further_reading = "".join(
        f"<li>{_esc(item)}</li>" for item in lesson["further_reading"]
    )
    return (
        f'<article class="lesson" data-lesson-id="{_esc(lesson["id"])}" '
        'data-review="needs-human-review">'
        f"<h3>{_esc(lesson['title'])}</h3>"
        '<p class="review-badge">مسودة تعليمية — <code>needs-human-review</code></p>'
        f'<div class="explanation">{explanation}</div>'
        + _render_diagram(lesson["diagram"], lesson["id"])
        + '<div class="lesson-example"><h4>مثال افتراضي</h4>'
        f"<p>{_esc(lesson['example'])}</p></div>"
        + _render_quiz(lesson)
        + f'<div class="further-reading"><h4>قراءة أكتر</h4><ul>{further_reading}</ul></div>'
        "</article>"
    )


def _render_level(
    level: dict[str, Any], index: int, pass_score: int
) -> str:
    lock_html = ""
    if index > 0:
        lock_html = (
            '<div class="level-lock" hidden>'
            "<p>المستوى ده مقفول. عشان يفتح لازم تجيب "
            f"{pass_score}% أو أكتر في كويز كل دروس المستوى اللي قبله، "
            "أو تقدر تتخطاه وتفتحه فوراً.</p>"
            f'<button type="button" class="skip-button" '
            f'data-skip-level="{_esc(level["id"])}">تخطي المستوى وفتحه</button>'
            "</div>"
        )
    lessons = "".join(_render_lesson(lesson) for lesson in level["lessons"])
    return (
        f'<section class="level" data-level-id="{_esc(level["id"])}" '
        f'data-level-order="{index}">'
        f'<header class="level-head"><h2>{_esc(level["title"])}</h2>'
        f'<p>{_esc(level["description"])}</p></header>'
        f"{lock_html}"
        f'<div class="level-body">{lessons}</div>'
        "</section>"
    )


def render_learning_page(payload: Any) -> str:
    """Validate the curriculum and return the full offline RTL HTML page."""
    validate_curriculum(payload)
    template = (ASSETS_DIR / "learn-business.html").read_text(encoding="utf-8")
    css = (ASSETS_DIR / "learn-business.css").read_text(encoding="utf-8")
    script = (ASSETS_DIR / "learn-business.js").read_text(encoding="utf-8")
    disclaimer = (REFERENCES_DIR / "disclaimer.txt").read_text(
        encoding="utf-8"
    ).strip()
    pass_score = payload["pass_score"]
    content = "".join(
        _render_level(level, index, pass_score)
        for index, level in enumerate(payload["levels"])
    )
    return Template(template).substitute(
        title=_esc(payload["title"]),
        description=_esc(payload["description"]),
        pass_score=str(pass_score),
        pass_note=_esc(payload["pass_note"]),
        css=css,
        script=script,
        content=content,
        disclaimer_top=_esc(disclaimer),
        disclaimer_bottom=_esc(disclaimer),
    )


def write_learning_page(
    data_path: str | Path, out_path: str | Path
) -> Path:
    """Validate the curriculum and write the page outside any git repository."""
    payload = load_curriculum(data_path)
    target = Path(out_path).expanduser().resolve()
    if inside_git_repo(target):
        raise LearnBusinessError(
            [f"learning page output must be outside any git repository: {target}"]
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_learning_page(payload), encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render the offline interactive business learning page."
    )
    parser.add_argument("--data", required=True, help="path to curriculum.json")
    parser.add_argument(
        "--out",
        required=True,
        help="output HTML path outside the repository",
    )
    args = parser.parse_args(argv)
    try:
        target = write_learning_page(args.data, args.out)
    except (ValueError, OSError, LearnBusinessError) as exc:
        print(f"Learn business page failed: {exc}", file=sys.stderr)
        return 1
    print(f"Learning page: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
