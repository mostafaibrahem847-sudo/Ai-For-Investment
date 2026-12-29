"""Skill-rule contract tests for all seven skills.

Status: pytest passing (2026-12-25).

Every skill must carry all eight hard rules, the exact Arabic refusal, and the
exact Arabic disclaimer, and its frontmatter must satisfy the Agent Skills limits.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO / "skills"
REFERENCES = REPO / "core" / "references"

EXPECTED_SKILLS = [
    "ai-for-investment",
    "explain-term",
    "learn-business",
    "market-overview",
    "nbe-products",
    "sharia-membership",
    "technical-analysis",
]

EXPECTED_REFUSAL = (
    "القرار ده محتاج متخصص. أنا هنا أساعدك تستكشف السوق وتفهمه، "
    "ومبرشحش شراء أو بيع أو أي قرار مالي. "
    "ارجع لمستشار استثمار مرخص من الهيئة العامة للرقابة المالية. "
    "ولو تحب، أعرض لك الأرقام والمخاطر وأشرحها، عشان تروح له وانت فاهم."
)
EXPECTED_DISCLAIMER = (
    "التقرير ده للتحليل والتعليم فقط، ومش نصيحة استثمارية. "
    "القرارات المالية مسؤوليتك، ومفيش توصية بشراء أو بيع."
)

RULE_MARKERS = [
    "Never recommend buying, selling, holding",
    "gets the exact Arabic refusal",
    "No entry or exit signals",
    "v1 only reports official EGX33 membership",
    "from a user-supplied list",
    "No screening calculation of our own",
    "not a fatwa",
    "Never invent or estimate a number",
    "data gaps",
    "All calculations are done by scripts",
    "starts and ends with the short Arabic disclaimer",
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, flags=re.DOTALL)
    assert match, "SKILL.md must start with YAML frontmatter"
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        assert ":" in line, f"frontmatter line has no colon: {line!r}"
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def skill_files() -> list[Path]:
    return sorted(SKILLS_DIR.glob("*/SKILL.md"))


def test_skill_directories_match_expected_skills():
    found = sorted(path.parent.name for path in skill_files())
    assert found == EXPECTED_SKILLS


def test_exact_arabic_strings_match_reference_files():
    refusal = read(REFERENCES / "refusal.txt").strip()
    disclaimer = read(REFERENCES / "disclaimer.txt").strip()
    assert refusal == EXPECTED_REFUSAL
    assert disclaimer == EXPECTED_DISCLAIMER
    assert refusal.encode("utf-8") == (REFERENCES / "refusal.txt").read_bytes().strip()
    assert disclaimer.encode("utf-8") == (REFERENCES / "disclaimer.txt").read_bytes().strip()
    for path in (REFERENCES / "refusal.txt", REFERENCES / "disclaimer.txt"):
        text = read(path)
        assert "\\u" not in text.lower()
        assert "?" not in text


@pytest.mark.parametrize("skill_dir", EXPECTED_SKILLS)
def test_skill_frontmatter_valid(skill_dir: str):
    text = read(SKILLS_DIR / skill_dir / "SKILL.md")
    fields = parse_frontmatter(text)
    assert fields["name"] == skill_dir
    assert len(fields["name"]) <= 64
    assert re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", fields["name"])
    description = fields["description"]
    assert description
    assert len(description) <= 1024
    assert re.search(r"[\u0600-\u06FF]", description), "Arabic trigger example is required"
    assert re.search(r"[A-Za-z]{4,}", description), "English trigger description is required"


@pytest.mark.parametrize("skill_dir", EXPECTED_SKILLS)
def test_skill_carries_hard_rules_refusal_and_disclaimer(skill_dir: str):
    text = read(SKILLS_DIR / skill_dir / "SKILL.md")
    for marker in RULE_MARKERS:
        assert marker in text, f"{skill_dir} is missing rule marker: {marker}"
    assert EXPECTED_REFUSAL in text, f"{skill_dir} is missing the exact refusal"
    assert EXPECTED_DISCLAIMER in text, f"{skill_dir} is missing the exact disclaimer"
    assert "references/refusal.txt" in text
    assert "references/disclaimer.txt" in text
    assert "references/country-research.md" in text
    assert "references/book-workflow.md" in text
    assert "resources/README.md" in text
    assert "انت عايش في أنهي بلد؟" in text
    assert "### Exact refusal" in text
    assert "### Exact disclaimer" in text
    assert "nothing else. Then stop." in text
    assert "simple Egyptian Arabic" in text


@pytest.mark.parametrize("skill_dir", EXPECTED_SKILLS)
def test_skill_has_generated_core_copies(skill_dir: str):
    skill = SKILLS_DIR / skill_dir
    for part in ("references", "scripts", "assets"):
        assert (skill / part).is_dir(), f"{skill_dir} missing generated {part}/"
    assert (skill / "references" / "refusal.txt").is_file()
    assert (skill / "references" / "disclaimer.txt").is_file()
    assert read(skill / "references" / "refusal.txt").strip() == EXPECTED_REFUSAL
    assert read(skill / "references" / "disclaimer.txt").strip() == EXPECTED_DISCLAIMER
    assert (skill / "scripts" / "render_report.py").is_file()
    assert (skill / "scripts" / "ai4i" / "report.py").is_file()
    assert (skill / "assets" / "report.html").is_file()
    assert (skill / "references" / "book-workflow.md").is_file()
    assert read(skill / "resources" / "README.md") == read(REPO / "resources" / "README.md")


@pytest.mark.parametrize(
    "skill_dir",
    ["market-overview", "nbe-products", "technical-analysis", "sharia-membership"],
)
def test_report_skills_build_one_folder_with_html_and_pdf(skill_dir: str):
    text = read(SKILLS_DIR / skill_dir / "SKILL.md")
    assert "build_report.py" in text
    assert "html/index.html" in text
    assert "pdf/" in text
    assert "full folder path" in text
    assert "--workspace" in text
    assert "render_report.py" not in text


def test_router_puts_refusal_before_routing():
    text = read(SKILLS_DIR / "ai-for-investment" / "SKILL.md")
    assert text.index("### Exact refusal") < text.index("## Routing order")
    for specialist in (
        "market-overview",
        "nbe-products",
        "sharia-membership",
        "technical-analysis",
        "explain-term",
        "learn-business",
    ):
        assert specialist in text
    assert "Out of scope" in text
