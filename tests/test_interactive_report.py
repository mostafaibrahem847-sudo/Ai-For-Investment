"""Tests for interactive report HTML, charts, diagrams, and validation.

Status: pytest passing (2026-12-25).
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from ai4i import report
from ai4i.validate import ValidationError

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "sample_report.json"
DISCLAIMER = (REPO / "core" / "references" / "disclaimer.txt").read_text(
    encoding="utf-8"
).strip()


def sample_payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def pie_chart() -> dict:
    return {
        "title": "توزيع الإيرادات حسب القطاع",
        "type": "pie",
        "labels": ["قطاع أ", "قطاع ب"],
        "values": [60, 40],
        "unit": "في المية",
        "source_id": "S1",
        "as_of": "2026-12-23",
    }


def multi_series_chart() -> dict:
    return {
        "title": "مقارنة سنتين",
        "type": "bar",
        "labels": ["أ", "ب"],
        "series": [
            {"name": "2025", "values": [10, 20]},
            {"name": "2026", "values": [12, 22]},
        ],
        "unit": "مليون جنيه",
        "source_id": "S2",
        "as_of": "2026-12-23",
    }


def line_multi_chart() -> dict:
    return {
        "title": "اتجاه سنتين",
        "type": "line",
        "labels": ["يناير", "فبراير"],
        "series": [
            {"name": "الأولى", "values": [1, 2]},
            {"name": "التانية", "values": [2, 3]},
        ],
        "unit": "نقطة",
        "source_id": "S1",
        "as_of": "2026-12-23",
    }


def diagram() -> dict:
    return {
        "title": "إزاي الإيراد يتحول لربح",
        "hypothetical": True,
        "nodes": [
            {"id": "rev", "label": "إيراد", "detail": "فلوس دخلت من البيع."},
            {"id": "cost", "label": "تكلفة", "detail": "فلوس اتصرفت."},
        ],
        "edges": [{"from": "rev", "to": "cost", "label": "يخصم"}],
    }


def test_interactive_html_is_offline_rtl_and_has_accessible_controls():
    payload = sample_payload()
    payload["charts"].append(pie_chart())
    payload["charts"].append(multi_series_chart())
    payload["charts"].append(line_multi_chart())
    payload["diagrams"] = [diagram()]

    html = report.render_interactive_html(payload)
    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="ar" dir="rtl">' in html
    assert 'name="viewport"' in html
    assert "data-chart-id=\"chart-0\"" in html
    assert "data-chart-type=\"pie\"" in html
    assert "data-toggle-series=\"1\"" in html
    assert 'aria-pressed="true"' in html
    assert "data-chart-id=\"chart-4\"" in html
    assert "data-node-id=\"rev\"" in html
    assert html.count(DISCLAIMER) == 2

    # Every chart is inline SVG, and the interactive points are keyboard focusable.
    assert html.count("<svg ") == 5
    assert "tabindex=\"0\"" in html
    assert 'role="img"' in html
    assert "pointerover" in html
    assert "focusin" in html
    assert "تم إخفاء" in html
    assert "chart-detail" in html
    assert "diagram-detail" in html

    # Mobile and focus styles live in the inline stylesheet.
    assert "@media screen and (max-width: 600px)" in html
    assert ":focus-visible" in html
    assert "prefers-reduced-motion" in html

    # No external stylesheet, script, image, font, or CDN reference.
    assert "<script src" not in html
    assert "<link" not in html
    assert "<img" not in html
    assert "@import" not in html
    assert "url(http" not in html
    for cdn in ("cdn.", "//cdn", "cdnjs", "unpkg", "jsdelivr", "googleapis"):
        assert cdn not in html.lower()
    assert "data:font/ttf;base64," in html


def test_static_html_stays_static_and_includes_same_chart_types():
    payload = sample_payload()
    payload["charts"] = [pie_chart(), multi_series_chart(), line_multi_chart()]
    payload["diagrams"] = [diagram()]
    html = report.render_html(payload)
    assert html.count("<svg ") == 3
    assert "data-chart-type=\"pie\"" in html
    assert "data-chart-type=\"bar\"" in html
    assert "data-chart-type=\"line\"" in html
    assert 'class="chart-legend"' in html
    assert "مثال افتراضي" in html
    assert "diagram-details" in html
    assert "chart-detail" not in html
    assert "data-toggle-series" not in html
    assert "<button type=\"button\" class=\"diagram-node\"" not in html
    assert "<script" not in html


@pytest.mark.parametrize(
    ("mutate", "expected_error"),
    [
        (
            lambda c: c.__setitem__("values", [100]),
            "pie chart needs at least two parts",
        ),
        (
            lambda c: c.__setitem__("values", [120, -20]),
            "pie chart values must be positive",
        ),
        (
            lambda c: c.__setitem__("values", [120, 0]),
            "pie chart values must be positive",
        ),
        (
            lambda c: c.__setitem__("title", "توزيع المحفظة المقترح"),
            "not a suggested portfolio allocation",
        ),
        (
            lambda c: c.__setitem__("labels", ["توزيع مقترح", "قطاع ب"]),
            "not a suggested portfolio allocation",
        ),
        (
            lambda c: c.__setitem__("title", "Suggested portfolio allocation"),
            "not a suggested portfolio allocation",
        ),
        (
            lambda c: c.pop("source_id"),
            "source_id is required",
        ),
        (
            lambda c: c.__setitem__("source_id", "S9"),
            "source_id 'S9' is not in sources",
        ),
        (
            lambda c: c.__setitem__("series", [{"name": "أ", "values": [60, 40]}]),
            "series is not allowed for pie charts",
        ),
    ],
)
def test_pie_chart_rejects_bad_or_allocation_data(mutate, expected_error):
    payload = sample_payload()
    payload["charts"] = [pie_chart()]
    mutate(payload["charts"][0])
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert expected_error in str(excinfo.value)


def test_multi_series_validation_rejects_bad_series():
    payload = sample_payload()
    payload["charts"] = [multi_series_chart()]
    chart = payload["charts"][0]
    chart["values"] = [1, 2]
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "use either values or series, not both" in str(excinfo.value)

    payload = sample_payload()
    payload["charts"] = [multi_series_chart()]
    payload["charts"][0]["series"][0]["values"] = [1]
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "series[0].values must match labels length" in str(excinfo.value)

    payload = sample_payload()
    payload["charts"] = [multi_series_chart()]
    payload["charts"][0]["series"][0]["values"] = [1, "2"]
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "series[0].values must contain finite numbers" in str(excinfo.value)

    payload = sample_payload()
    payload["charts"] = [multi_series_chart()]
    payload["charts"][0]["series"] = []
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "series must be a non-empty list" in str(excinfo.value)


def test_diagram_requires_hypothetical_label_and_valid_nodes_and_edges():
    payload = sample_payload()
    payload["diagrams"] = [diagram()]
    report.validate_document(payload)

    payload = sample_payload()
    payload["diagrams"] = [diagram()]
    payload["diagrams"][0]["hypothetical"] = False
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "hypothetical must be true" in str(excinfo.value)

    payload = sample_payload()
    payload["diagrams"] = [diagram()]
    payload["diagrams"][0]["nodes"] = [{"id": "a", "label": "أ"}]
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "at least two nodes" in str(excinfo.value)

    payload = sample_payload()
    payload["diagrams"] = [diagram()]
    payload["diagrams"][0]["nodes"][1]["id"] = "rev"
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "is duplicated" in str(excinfo.value)

    payload = sample_payload()
    payload["diagrams"] = [diagram()]
    payload["diagrams"][0]["edges"][0]["to"] = "missing"
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(payload)
    assert "is not a node id" in str(excinfo.value)


def test_no_data_shows_gap_in_both_static_and_interactive_html():
    payload = sample_payload()
    payload["charts"] = []
    payload["figures"] = []
    for render in (report.render_html, report.render_interactive_html):
        html = render(payload)
        assert "الرسوم البيانية" in html
        assert "مفيش بيانات كفاية للرسم البياني" in html
        assert "<svg " not in html
        assert "مفيش أرقام مسجلة في التقرير ده." in html


def test_interactive_html_escapes_dynamic_text_and_script_breakouts():
    payload = sample_payload()
    payload["title"] = '<script>alert("t")</script>'
    payload["charts"][0]["title"] = '<img src=x onerror="h">'
    payload["charts"][0]["labels"][0] = "<b>label</b>"
    payload["diagrams"] = [diagram()]
    payload["diagrams"][0]["nodes"][0]["label"] = "<script>node</script>"
    payload["diagrams"][0]["nodes"][0]["detail"] = 'x" onmouseover="alert(1)'
    html = report.render_interactive_html(payload)
    assert '<script>alert("t")</script>' not in html
    assert '<img src=x onerror="h">' not in html
    assert "<b>label</b>" not in html
    assert "<script>node</script>" not in html
    assert "&lt;script&gt;alert(&quot;t&quot;)&lt;/script&gt;" in html
    assert "&lt;img src=x onerror=&quot;h&quot;&gt;" in html
    assert "&lt;b&gt;label&lt;/b&gt;" in html
    assert "&lt;script&gt;node&lt;/script&gt;" in html
    assert 'x&quot; onmouseover=&quot;alert(1)' in html


def test_html_assets_have_no_external_urls_or_resource_tags():
    assets = REPO / "core" / "assets"
    for name in (
        "report.html",
        "report.css",
        "report-interactive.html",
        "report-interactive.css",
        "report-interactive.js",
        "learn-business.html",
        "learn-business.css",
        "learn-business.js",
    ):
        text = (assets / name).read_text(encoding="utf-8")
        lowered = text.lower()
        assert "http://" not in lowered and "https://" not in lowered, name
        assert "@import" not in lowered and "url(http" not in lowered, name
        assert "<script src" not in lowered and "<link" not in lowered, name


def test_report_package_writes_interactive_html(tmp_path):
    from ai4i.report_package import build_report_package

    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    workspace = tmp_path / "workspace"

    def fake_pdf(payload, out_path):
        target = Path(out_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"%PDF-fake")
        return target

    folder = build_report_package(data, workspace, render_pdf_func=fake_pdf)
    html = (folder / "html" / "index.html").read_text(encoding="utf-8")
    assert "chart-detail" in html
    assert "data-toggle-series" in html
    assert "<script src" not in html
    assert (folder / "pdf" / f"{folder.name}.pdf").is_file()
