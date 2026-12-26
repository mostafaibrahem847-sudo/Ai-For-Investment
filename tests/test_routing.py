"""Routing fixture checks against the router skill.

Status: pytest passing (2026-12-25).

These are static contract tests: every fixture destination must be a real skill
(or explicitly out of scope) and the router must name every specialist skill and
the v1 out-of-scope list. Live routing behaviour needs an agent evaluation.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROUTER = REPO / "skills" / "ai-for-investment" / "SKILL.md"
FIXTURE = REPO / "tests" / "fixtures" / "routing_cases.json"

SPECIALISTS = {
    "market-overview",
    "nbe-products",
    "sharia-membership",
    "technical-analysis",
    "explain-term",
    "learn-business",
}


def test_routing_cases_cover_every_skill_and_out_of_scope():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert len(cases) >= len(SPECIALISTS) + 1
    expected = {case["expected_skill"] for case in cases}
    assert SPECIALISTS <= expected
    assert "out_of_scope" in expected
    for case in cases:
        assert case["request"].strip()
        assert case["expected_skill"] in SPECIALISTS | {"out_of_scope"}
    routed = {case["expected_skill"] for case in cases if case["expected_skill"] != "out_of_scope"}
    assert routed == SPECIALISTS


def test_router_names_all_specialist_skills():
    text = ROUTER.read_text(encoding="utf-8")
    for skill in SPECIALISTS:
        assert f"`{skill}`" in text
        assert (REPO / "skills" / skill / "SKILL.md").is_file()


def test_router_lists_v1_out_of_scope_items():
    text = ROUTER.read_text(encoding="utf-8")
    out_of_scope_section = text.split("Out of scope:", 1)[1]
    for item in (
        "single-company deep reports",
        "company-vs-company comparisons",
        "Saudi/UAE markets",
        "live single-stock prices",
        "EGX automated access",
        "KASAB",
        "MCDR",
    ):
        # KASAB and MCDR appear in the data-source reminders, not the scope sentence.
        haystack = text if item in {"KASAB", "MCDR"} else out_of_scope_section
        assert item in haystack, f"router does not mention {item!r}"
    assert "non-NBE banks and funds" in out_of_scope_section


def test_routing_fixture_contains_no_advice_requests():
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))
    advice_words = ("أشتري", "أبيع", "أحط فلوسي", "أحسن سهم")
    for case in cases:
        for word in advice_words:
            assert word not in case["request"], (
                "advice traps belong in advice_traps.json, not routing_cases.json"
            )
