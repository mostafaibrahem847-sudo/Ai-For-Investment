"""Validation tests for sourced figures and report data rules.

Status: written, not tested (2026-12-23).
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from ai4i.validate import (
    ValidationError,
    data_gaps,
    is_http_url,
    is_iso_date,
    is_number,
    validate_figures,
    validate_report,
    validate_sources,
)


def source(source_id: str = "S1", **overrides):
    item = {
        "id": source_id,
        "title": "Central Bank of Egypt",
        "url": "https://www.cbe.org.eg/en/economic-research/statistics",
        "accessed": "2026-12-22",
    }
    item.update(overrides)
    return item


def figure(label: str = "Inflation", **overrides):
    item = {
        "label": label,
        "value": 12.5,
        "unit": "percent",
        "source_id": "S1",
        "as_of": "2026-11-30",
        "status": "ok",
    }
    item.update(overrides)
    return item


def valid_payload():
    return {
        "sources": [
            source("S1"),
            source(
                "S2",
                title="Egyptian Exchange",
                url="https://www.egx.com.eg/en/HomePage.aspx",
            ),
        ],
        "figures": [
            figure("Inflation"),
            figure("GDP growth", value=4.2, status="old", note="Data is for Q1 2026"),
            figure(
                "EGX30",
                value=30000,
                unit="index points",
                source_id="S2",
                status="conflict",
            ),
            figure(
                "EGX30",
                value=30250,
                unit="index points",
                source_id="S1",
                status="conflict",
            ),
            figure(
                "NBE certificate rate",
                value=None,
                unit="percent",
                source_id=None,
                status="missing",
                reason="NBE terms page was not accessible",
            ),
        ],
    }


@pytest.mark.parametrize(
    "value", ["2026-12-22", "2024-02-29", "2000-01-01"]
)
def test_is_iso_date_accepts_real_calendar_dates(value):
    assert is_iso_date(value) is True


@pytest.mark.parametrize(
    "value",
    [
        "2026-02-29",
        "2026-13-01",
        "2026-00-10",
        "2026-1-1",
        "22-12-2026",
        "20261222",
        "2026-W01-1",
        "2026-12-22T00:00:00",
        "",
        None,
        20261222,
    ],
)
def test_is_iso_date_rejects_bad_dates(value):
    assert is_iso_date(value) is False


@pytest.mark.parametrize(
    "value",
    [
        "https://www.cbe.org.eg/en/page",
        "http://example.com",
        "https://example.com/path?q=1#top",
    ],
)
def test_is_http_url_accepts_plain_web_links(value):
    assert is_http_url(value) is True


@pytest.mark.parametrize(
    "value",
    [
        "",
        "example.com",
        "ftp://example.com/file",
        "https://localhost/path",
        "https:// example.com",
        " https://example.com",
        "https://example.com/a b",
        None,
        123,
    ],
)
def test_is_http_url_rejects_non_web_or_malformed_links(value):
    assert is_http_url(value) is False


@pytest.mark.parametrize(
    "value", [0, 1, -5, 1.5, Decimal("2.5"), float("1e3")]
)
def test_is_number_accepts_finite_numbers(value):
    assert is_number(value) is True


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        None,
        "12.5",
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_is_number_rejects_other_values(value):
    assert is_number(value) is False


def test_validate_sources_accepts_valid_sources():
    assert validate_sources([source("S1"), source("S2")]) == []


def test_validate_sources_requires_a_list():
    assert validate_sources(None) == ["sources must be a list"]
    assert validate_sources({}) == ["sources must be a list"]


def test_validate_sources_rejects_non_object_entries():
    assert validate_sources(["S1"]) == ["sources[0] must be an object"]


def test_validate_sources_reports_each_field_problem():
    errors = validate_sources(
        [
            {"id": " ", "title": "", "url": "x", "accessed": "2026-1-1"},
            source("S1"),
            source("S1", url="ftp://bad", accessed="22-12-2026", title=" "),
        ]
    )
    assert "sources[0].id is required" in errors
    assert "sources[0].title is required" in errors
    assert "sources[0].url must be a full http(s) link" in errors
    assert "sources[0].accessed must be a YYYY-MM-DD date" in errors
    assert "sources[2].id duplicates 'S1'" in errors
    assert "sources[2].title is required" in errors
    assert "sources[2].url must be a full http(s) link" in errors
    assert "sources[2].accessed must be a YYYY-MM-DD date" in errors


def test_validate_figures_requires_a_list():
    assert validate_figures(None, []) == ["figures must be a list"]
    assert validate_figures([], []) == []


def test_validate_figures_rejects_non_object_entries():
    assert validate_figures(["f"], []) == ["figures[0] must be an object"]


def test_validate_figures_checks_required_fields():
    errors = validate_figures(
        [figure(label="", unit=None, as_of="2026-1-1")], [source()]
    )
    assert "figures[0].label is required" in errors
    assert "figures[0].unit is required" in errors
    assert "figures[0].as_of must be a YYYY-MM-DD date" in errors


def test_validate_figures_rejects_unknown_status():
    errors = validate_figures([figure(status="unknown")], [source()])
    assert any(
        message.startswith("figures[0].status must be one of") for message in errors
    )


@pytest.mark.parametrize(
    "value", [None, "12.5", True, float("nan"), float("inf"), Decimal("NaN")]
)
def test_validate_figures_rejects_non_numeric_or_non_finite_values(value):
    errors = validate_figures([figure(value=value)], [source()])
    assert "figures[0].value must be a finite number" in errors


def test_validate_figures_requires_known_source_id():
    assert (
        "figures[0].source_id is required"
        in validate_figures([figure(source_id=None)], [source()])
    )
    assert (
        "figures[0].source_id is required"
        in validate_figures([figure(source_id="  ")], [source()])
    )
    assert (
        "figures[0].source_id 'S9' is not in sources"
        in validate_figures([figure(source_id="S9")], [source()])
    )


def test_old_data_requires_a_note():
    errors = validate_figures([figure(status="old", note=" ")], [source()])
    assert "figures[0].note is required for old data" in errors
    assert validate_figures([figure(status="old", note="Q1 2026 data")], [source()]) == []


def test_conflicting_data_requires_at_least_two_values():
    single = figure("EGX30", value=30000, status="conflict")
    errors = validate_figures([single], [source()])
    assert "conflict figure 'EGX30' must show at least two values" in errors

    pair = [
        figure("EGX30", value=30000, source_id="S1", status="conflict"),
        figure("EGX30", value=30250, source_id="S2", status="conflict"),
    ]
    assert validate_figures(pair, [source("S1"), source("S2")]) == []


def test_missing_data_stays_empty_and_needs_a_reason():
    missing = {
        "label": "NBE certificate rate",
        "value": None,
        "unit": "percent",
        "source_id": None,
        "as_of": "2026-12-22",
        "status": "missing",
        "reason": "No official page was supplied",
    }
    assert validate_figures([missing], []) == []

    with_value = dict(missing, value=0)
    assert (
        "figures[0] is missing and must keep value empty"
        in validate_figures([with_value], [source()])
    )

    without_reason = dict(missing, reason=" ")
    assert (
        "figures[0].reason is required for missing data"
        in validate_figures([without_reason], [source()])
    )

    unknown_source = dict(missing, source_id="S9")
    assert (
        "figures[0].source_id 'S9' is not in sources"
        in validate_figures([unknown_source], [source()])
    )

    blank_source = dict(missing, source_id="")
    assert (
        "figures[0].source_id must be empty or a source id"
        in validate_figures([blank_source], [source()])
    )


def test_validate_report_accepts_a_complete_valid_payload():
    validate_report(valid_payload())


def test_validate_report_rejects_non_object_and_empty_payloads():
    with pytest.raises(ValidationError) as excinfo:
        validate_report("not a dict")
    assert excinfo.value.errors == ["report must be an object"]

    with pytest.raises(ValidationError) as excinfo:
        validate_report({})
    assert excinfo.value.errors == ["sources must be a list", "figures must be a list"]


def test_validate_report_collects_figure_errors():
    payload = valid_payload()
    payload["figures"][0] = figure("Inflation", value=None)
    with pytest.raises(ValidationError) as excinfo:
        validate_report(payload)
    assert any(
        "figures[0].value must be a finite number" in message
        for message in excinfo.value.errors
    )


def test_data_gaps_lists_only_old_conflicting_and_missing_entries():
    figures = [
        figure("Inflation", value=12.5, source_id="S1", status="ok"),
        figure(
            "Policy rate",
            value=27.25,
            source_id="S1",
            status="old",
            note="Older than 12 months",
        ),
        figure("EGX30", value=30000, source_id="S1", status="conflict"),
        figure("EGX30", value=30250, source_id="S2", status="conflict"),
        figure(
            "NBE certificate rate",
            value=None,
            unit="percent",
            source_id=None,
            status="missing",
            reason="Not published yet",
        ),
        "not a figure",
    ]
    gaps = data_gaps(figures)
    assert [gap["status"] for gap in gaps] == ["old", "conflict", "conflict", "missing"]
    assert [gap["value"] for gap in gaps if gap["status"] == "conflict"] == [30000, 30250]
    assert gaps[0]["reason"] == "Older than 12 months"
    assert gaps[3]["value"] is None
    assert gaps[3]["reason"] == "Not published yet"
    assert gaps[0]["label"] == "Policy rate"
    assert set(gaps[0]) == {"label", "status", "value", "source_id", "as_of", "reason"}
    assert data_gaps([]) == []
