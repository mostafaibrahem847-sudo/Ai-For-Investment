"""Tests for the learn-business skill, curriculum, page renderer, and quiz flow.

Status: pytest passing (2026-12-26); browser test needs Playwright and a local
Chrome/Edge install and skips with a note when missing.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import learn_business as learn

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "learn-business"
CURRICULUM_PATH = SKILL / "curriculum.json"
DISCLAIMER = (REPO / "core" / "references" / "disclaimer.txt").read_text(
    encoding="utf-8"
).strip()

LESSON_IDS = [
    "business-model",
    "revenue-cost",
    "profit",
    "cash-flow",
    "break-even",
    "financial-statements",
    "debt",
    "market-competition",
]


def curriculum() -> dict:
    return json.loads(CURRICULUM_PATH.read_text(encoding="utf-8"))


def test_curriculum_has_three_levels_and_eight_lessons():
    payload = curriculum()
    learn.validate_curriculum(payload)
    assert [level["id"] for level in payload["levels"]] == [
        "beginner",
        "intermediate",
        "advanced",
    ]
    lessons = [
        lesson for level in payload["levels"] for lesson in level["lessons"]
    ]
    assert [lesson["id"] for lesson in lessons] == LESSON_IDS
    assert payload["needs_human_review"] is True
    for level in payload["levels"]:
        assert level["title"] and level["description"]
    for lesson in lessons:
        assert lesson["needs_human_review"] is True
        assert lesson["explanation"], lesson["id"]
        assert lesson["diagram"]["hypothetical"] is True
        assert len(lesson["diagram"]["nodes"]) >= 2
        assert "مثال افتراضي" in lesson["example"]
        assert 3 <= len(lesson["quiz"]) <= 5
        assert lesson["further_reading"]


def test_rendered_page_is_offline_rtl_with_hypothetical_labels_and_review_marks():
    payload = curriculum()
    html = learn.render_learning_page(payload)
    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="ar" dir="rtl">' in html
    assert 'name="viewport"' in html
    assert html.count(DISCLAIMER) == 2
    assert "needs-human-review" in html
    assert html.count('data-review="needs-human-review"') == 8
    assert html.count('<figure class="lesson-diagram"') == 8
    assert html.count("مثال افتراضي") >= 16
    assert html.count('<form class="lesson-quiz"') == 8
    assert "تخطي المستوى وفتحه" in html
    assert 'class="diagram-node"' in html
    assert 'class="diagram-detail"' in html
    assert 'aria-live="polite"' in html
    assert 'type="radio"' in html
    assert 'data-correct="true"' in html
    assert 'data-correct="false"' in html
    assert ":focus-visible" in html
    assert "prefers-reduced-motion" in html
    assert "max-width: 600px" in html

    # Self-contained: inline CSS/JS only, no external resource or URL.
    assert "<style>" in html
    assert "<script>" in html
    assert "<script src" not in html
    assert "<link" not in html
    assert "<img" not in html
    assert "@import" not in html
    assert "url(http" not in html
    assert "http://" not in html
    assert "https://" not in html
    for cdn in ("cdn.", "//cdn", "cdnjs", "unpkg", "jsdelivr", "googleapis"):
        assert cdn not in html.lower()


def test_quiz_scoring_rule_is_in_page_script():
    html = learn.render_learning_page(curriculum())
    assert 'data-pass-score="70"' in html
    assert "Math.round((correct * 100) / total)" in html
    assert "percent >= passScore" in html
    assert "localStorage.getItem(storageKey)" in html
    assert "localStorage.setItem(storageKey" in html
    assert "markStorageUnavailable" in html
    assert "المتصفح مش بيسمح بحفظ التقدم" in html


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda p: p.__setitem__("pass_score", 0), "pass_score"),
        (lambda p: p.__setitem__("needs_human_review", False), "needs_human_review"),
        (
            lambda p: p["levels"][0]["lessons"][0].__setitem__(
                "needs_human_review", False
            ),
            "needs_human_review",
        ),
        (
            lambda p: p["levels"][0]["lessons"][0]["diagram"].__setitem__(
                "hypothetical", False
            ),
            "hypothetical",
        ),
        (
            lambda p: p["levels"][0]["lessons"][0]["quiz"][0].__setitem__(
                "answer", 99
            ),
            "answer",
        ),
        (
            lambda p: p["levels"][0]["lessons"][0]["diagram"]["edges"][0].__setitem__(
                "to", "missing"
            ),
            "node ids",
        ),
        (
            lambda p: p["levels"][1]["lessons"][0].__setitem__("id", "profit"),
            "duplicated",
        ),
        (
            lambda p: p["levels"][1]["lessons"][0].__setitem__("explanation", []),
            "explanation",
        ),
    ],
)
def test_curriculum_validation_rejects_bad_content(mutate, message):
    payload = curriculum()
    mutate(payload)
    with pytest.raises(learn.LearnBusinessError) as exc:
        learn.validate_curriculum(payload)
    assert message in str(exc.value)


def test_write_learning_page_outside_repo_and_refuse_repo_path(tmp_path):
    out = learn.write_learning_page(CURRICULUM_PATH, tmp_path / "learn.html")
    assert out.is_file()
    assert "data-level-id=\"beginner\"" in out.read_text(encoding="utf-8")

    inside = SKILL / "should-never-be-written.html"
    with pytest.raises(learn.LearnBusinessError) as exc:
        learn.write_learning_page(CURRICULUM_PATH, inside)
    assert "outside any git repository" in str(exc.value)
    assert not inside.exists()


def test_invalid_curriculum_file_writes_nothing(tmp_path):
    bad = tmp_path / "bad.json"
    payload = curriculum()
    payload["levels"] = []
    bad.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "learn.html"
    assert learn.main(["--data", str(bad), "--out", str(out)]) == 1
    assert not out.exists()


def test_cli_writes_learning_page(tmp_path):
    out = tmp_path / "learn" / "index.html"
    assert learn.main(["--data", str(CURRICULUM_PATH), "--out", str(out)]) == 0
    assert out.is_file()


def open_page(page, html_path: Path):
    page.goto(html_path.resolve().as_uri(), wait_until="load")


def test_quiz_scoring_unlock_and_skip_in_real_browser(tmp_path):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright

    from ai4i import report

    executable = report.installed_browser_path()
    if executable is None:
        pytest.skip("No installed Chrome or Edge found")

    out = learn.write_learning_page(CURRICULUM_PATH, tmp_path / "learn.html")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=str(executable))
        try:
            context = browser.new_context()
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            open_page(page, out)

            scored = page.evaluate(
                "window.AI4ILearn.scoreQuiz([true, true, true, false])"
            )
            assert scored == {
                "correct": 3,
                "total": 4,
                "percent": 75,
                "passed": True,
            }
            failed = page.evaluate(
                "window.AI4ILearn.scoreQuiz([true, true, false, false])"
            )
            assert failed == {
                "correct": 2,
                "total": 4,
                "percent": 50,
                "passed": False,
            }

            intermediates = page.locator('[data-level-id="intermediate"]')
            advanced = page.locator('[data-level-id="advanced"]')
            assert intermediates.locator(".level-body").is_hidden()
            assert intermediates.locator(".level-lock").is_visible()
            assert advanced.locator(".level-body").is_hidden()

            # Diagram nodes are keyboard-operable buttons.
            node = page.locator('[data-lesson-id="business-model"] .diagram-node').first
            node.focus()
            page.keyboard.press("Enter")
            assert "العميل" in page.locator(
                '[data-lesson-id="business-model"] .diagram-detail'
            ).inner_text()

            # Passing every beginner lesson unlocks the intermediate level.
            for lesson_id in ("business-model", "revenue-cost", "profit"):
                lesson = page.locator(f'[data-lesson-id="{lesson_id}"]')
                radios = lesson.locator('input[type="radio"][data-correct="true"]')
                for index in range(radios.count()):
                    radios.nth(index).check()
                lesson.locator(".quiz-submit").click()
                assert (
                    lesson.locator(".quiz-result").get_attribute("data-status")
                    == "passed"
                )
            assert intermediates.locator(".level-body").is_visible()
            assert advanced.locator(".level-body").is_hidden()

            # Progress persists across a reload in the browser.
            page.reload(wait_until="load")
            assert intermediates.locator(".level-body").is_visible()
            assert advanced.locator(".level-body").is_hidden()

            # Passing every intermediate lesson unlocks advanced.
            for lesson_id in ("cash-flow", "break-even", "financial-statements"):
                lesson = page.locator(f'[data-lesson-id="{lesson_id}"]')
                radios = lesson.locator('input[type="radio"][data-correct="true"]')
                for index in range(radios.count()):
                    radios.nth(index).check()
                lesson.locator(".quiz-submit").click()
            assert advanced.locator(".level-body").is_visible()

            # Incomplete quizzes show a prompt instead of a score.
            advanced_lesson = page.locator('[data-lesson-id="debt"]')
            advanced_lesson.locator(".quiz-submit").click()
            assert (
                advanced_lesson.locator(".quiz-result").get_attribute("data-status")
                == "retry"
            )
            assert "جاوب على كل الأسئلة" in advanced_lesson.locator(
                ".quiz-result"
            ).inner_text()
            assert not errors
            context.close()

            # Storage blocked: page still works in-session and shows the note.
            context = browser.new_context()
            context.add_init_script(
                "Object.defineProperty(window, 'localStorage', "
                "{ get: function () { throw new Error('storage blocked'); } });"
            )
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            open_page(page, out)
            assert page.locator("#storage-note").is_visible()
            assert "هتشتغل في الجلسة" in page.locator("#storage-note").inner_text()
            page.locator('[data-level-id="intermediate"] [data-skip-level]').click()
            assert page.locator(
                '[data-level-id="intermediate"] .level-body'
            ).is_visible()
            assert "intermediate" in page.evaluate(
                "window.AI4ILearn.state().skipped"
            )
            assert "intermediate" in page.evaluate(
                "Object.keys(window.AI4ILearn.state().unlocked)"
            )
            assert not errors
            context.close()
        finally:
            browser.close()
