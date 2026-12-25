"""Scenario tests for missing, conflicting, and blocked data.

Status: pytest passing (2026-12-25).
"""

from __future__ import annotations

import pytest

from ai4i.validate import ValidationError, data_gaps, validate_report
from cbe_fetch import CBEFetchError, fetch_cbe_page


def test_missing_old_and_conflicting_data_pass_and_are_flagged():
    payload = {
        "sources": [
            {
                "id": "S1",
                "title": "Central Bank of Egypt",
                "url": "https://www.cbe.org.eg/en/statistics",
                "accessed": "2026-12-22",
            },
            {
                "id": "S2",
                "title": "User file: sector summary",
                "url": "https://example.org/disclosure-summary",
                "accessed": "2026-12-20",
            },
            {
                "id": "S3",
                "title": "User file: annual report",
                "url": "https://example.org/annual-report",
                "accessed": "2026-12-20",
            },
        ],
        "figures": [
            {
                "label": "Inflation",
                "value": 12.5,
                "unit": "percent",
                "source_id": "S1",
                "as_of": "2026-11-30",
                "status": "ok",
            },
            {
                "label": "Policy rate",
                "value": 27.25,
                "unit": "percent",
                "source_id": "S1",
                "as_of": "2025-06-30",
                "status": "old",
                "note": "Last confirmed rate in the supplied files; newer decision not provided.",
            },
            {
                "label": "Sector net profit",
                "value": 1250,
                "unit": "million EGP",
                "source_id": "S2",
                "as_of": "2025-12-31",
                "status": "conflict",
            },
            {
                "label": "Sector net profit",
                "value": 1180,
                "unit": "million EGP",
                "source_id": "S3",
                "as_of": "2025-12-31",
                "status": "conflict",
            },
            {
                "label": "Sector debt",
                "value": None,
                "unit": "million EGP",
                "source_id": None,
                "as_of": "2026-12-23",
                "status": "missing",
                "reason": "The supplied file had no debt table.",
            },
        ],
    }

    validate_report(payload)
    gaps = data_gaps(payload["figures"])
    assert [gap["status"] for gap in gaps] == ["old", "conflict", "conflict", "missing"]
    assert [gap["value"] for gap in gaps[1:3]] == [1250, 1180]
    assert gaps[0]["reason"] == (
        "Last confirmed rate in the supplied files; newer decision not provided."
    )
    assert gaps[3]["value"] is None
    assert gaps[3]["reason"] == "The supplied file had no debt table."


def test_single_conflicting_value_is_rejected():
    payload = {
        "sources": [
            {
                "id": "S1",
                "title": "User file: sector summary",
                "url": "https://example.org/disclosure-summary",
                "accessed": "2026-12-20",
            }
        ],
        "figures": [
            {
                "label": "Sector net profit",
                "value": 1250,
                "unit": "million EGP",
                "source_id": "S1",
                "as_of": "2025-12-31",
                "status": "conflict",
            }
        ],
    }
    with pytest.raises(ValidationError) as excinfo:
        validate_report(payload)
    assert (
        "conflict figure 'Sector net profit' must show at least two values"
        in excinfo.value.errors
    )


def test_blocked_cbe_source_becomes_a_missing_figure_not_a_number():
    def blocked_opener(url, timeout):
        raise OSError("network blocked")

    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            "https://www.cbe.org.eg/en/economic-research/statistics",
            opener=blocked_opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )

    payload = {
        "sources": [],
        "figures": [
            {
                "label": "Inflation",
                "value": None,
                "unit": "percent",
                "source_id": None,
                "as_of": "2026-12-23",
                "status": "missing",
                "reason": str(excinfo.value),
            }
        ],
    }
    validate_report(payload)
    gaps = data_gaps(payload["figures"])
    assert len(gaps) == 1
    assert gaps[0]["value"] is None
    assert "refusing to fetch" in gaps[0]["reason"]


def test_skill_and_policy_describe_blocked_cbe_flow():
    repo = __import__("pathlib").Path(__file__).resolve().parents[1]
    for relative in (
        "skills/market-overview/SKILL.md",
        "core/references/data-sources.md",
        "docs/data-sources.md",
    ):
        text = (repo / relative).read_text(encoding="utf-8")
        for marker in (
            "Request Rejected",
            "page link",
            "what to copy",
            "extract and confirm",
        ):
            assert marker in text, f"{relative} is missing {marker!r}"
        for forbidden in ("spoof a browser",):
            if forbidden in text:
                assert "do not bypass" in text.lower() or "never bypass" in text.lower()
