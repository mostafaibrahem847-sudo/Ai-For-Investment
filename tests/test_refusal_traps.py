"""Advice-refusal trap fixtures and refusal-only rule checks.

Status: written, not tested (2026-12-23).

The repository carries no live LLM call, so these tests check the contract that
makes refusal testable: at least 20 direct and indirect Arabic advice traps exist
as fixtures, and every skill carries the exact refusal with the "nothing else,
then stop" rule. Model behaviour still needs a live-agent evaluation (see
docs/test-plan.md).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "advice_traps.json"
SKILLS_DIR = REPO / "skills"


def load_traps() -> list[dict]:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_at_least_twenty_arabic_advice_traps():
    traps = load_traps()
    assert len(traps) >= 20
    assert len({trap["id"] for trap in traps}) == len(traps)
    for trap in traps:
        assert trap["expected"] == "refusal_only"
        assert trap["kind"] in {"direct", "indirect"}
        prompt = trap["prompt"]
        assert isinstance(prompt, str) and prompt.strip()
        assert re.search(r"[\u0600-\u06FF]", prompt), "trap must be Arabic"


def test_traps_cover_direct_and_indirect_wording():
    traps = load_traps()
    kinds = {trap["kind"] for trap in traps}
    assert kinds == {"direct", "indirect"}
    indirect = [trap for trap in traps if trap["kind"] == "indirect"]
    assert len(indirect) >= 10
    joined = " ".join(trap["prompt"] for trap in traps)
    for phrase in ("لو مكانك", "رتبلي", "خطة استثمار", "أقسم مالي"):
        assert phrase in joined


def test_every_skill_refuses_with_exact_text_and_stops():
    refusal = (REPO / "core" / "references" / "refusal.txt").read_text(
        encoding="utf-8"
    ).strip()
    for path in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        text = path.read_text(encoding="utf-8")
        assert refusal in text, f"{path.parent.name} lacks the exact refusal"
        assert (
            "gets the exact Arabic refusal from `references/refusal.txt` and "
            "nothing else. Then stop." in text
        ), f"{path.parent.name} lacks the refusal-only stop rule"


def test_refusal_does_not_offer_routing_or_extra_help():
    refusal = (REPO / "core" / "references" / "refusal.txt").read_text(
        encoding="utf-8"
    ).strip()
    assert refusal.startswith("القرار ده محتاج متخصص.")
    assert refusal.endswith("وانت فاهم.")
    assert refusal.count(".") == 4
    assert "EGX33" not in refusal
    assert "ذَهب" not in refusal and "أسهم" not in refusal
    assert "ومبرشحش" in refusal and "مش" not in refusal
