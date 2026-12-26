"""Report validation and HTML rendering tests for ai4i.report.

Status: pytest passing (2026-12-25).
"""

from __future__ import annotations

import copy
import json
import sys
from html import escape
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


def test_sample_fixture_validates_and_renders_html():
    payload = sample_payload()
    report.validate_document(payload)
    html = report.render_html(payload)
    assert html.startswith("<!DOCTYPE html>")
    assert '<html lang="ar" dir="rtl">' in html
    assert "<title>نظرة على السوق المصري - بيانات تجريبية</title>" in html
    assert "٢٠٢٦" not in html
    assert "2026-12-23" in html


def test_report_disclaimer_is_first_and_last_content_twice():
    html = report.render_html(sample_payload())
    escaped = escape(DISCLAIMER, quote=True)
    assert html.count(escaped) == 2
    first = html.index(escaped)
    last = html.rindex(escaped)
    assert first < html.index('<p class="brand-line">')
    assert first < html.index('<p class="brand-line">')
    assert first < html.index("<h1")
    assert first < html.index('class="summary"')
    assert last > html.index('class="sources"')
    assert last > html.index("</main>")
    # Disclaimer appears before any dynamic summary text and after all sources.
    assert first < html.index("الملخص ده تجريبي")
    assert last > html.index("ملف بديل صناعي - اختبار")


def test_report_sections_figures_charts_gaps_terms_sources():
    html = report.render_html(sample_payload())
    for expected in (
        "ملخص سريع",
        "نظرة عامة",
        "الأرقام والمصادر",
        "الرسوم البيانية",
        "فجوات البيانات",
        "المخاطر وإيه اللي البيانات مش بتقوله",
        "مصطلحات بسيطة",
        "المصادر",
        "المصدر: ",
    ):
        assert expected in html

    # Figures table: values, dates, source links, status labels.
    for expected in (
        "التضخم السنوي",
        "12.5",
        "27.25",
        "1,250",
        "1,180",
        "في المية",
        "مليون جنيه",
        "2026-11-30",
        "https://www.cbe.org.eg/ar/Pages/default.aspx",
        "https://example.org/synthetic-sector-summary",
        "https://example.org/synthetic-sector-alternate",
        "متاح",
        "قديم",
        "تعارض",
        "ناقص",
        "—",
        "الملف اللي مع المستخدم مفيهوش جدول أسعار.",
        "آخر رقم متاح في الملف المرفق، والقرار الأحدث مش موجود.",
    ):
        assert expected in html

    # Charts: inline SVG and captions with unit, source link, date.
    assert html.count("<svg ") == 2
    assert html.count('<figure class="chart"') == 2
    assert html.count("<figure ") == 2
    assert "صافي ربح القطاع حسب المصدر" in html
    assert "تغير افتراضي على فترتين" in html
    assert "— المصدر: " in html

    # Terms and risks.
    assert "التضخم" in html
    assert "الزيادة في أسعار السلع والخدمات مع الوقت." in html
    assert "الأرقام القديمة ممكن تكون اتغيرت بعد تاريخ آخر تحديث." in html


def test_data_gaps_show_conflicting_values_both_and_missing_dash():
    html = report.render_html(sample_payload())
    gaps_section = html.split('<section class="gaps" id="data-gaps">', 1)[1].split(
        "</section>", 1
    )[0]
    for expected in (
        "سعر العائد الأساسي",
        "قديم",
        "صافي ربح القطاع",
        "تعارض",
        "1,250",
        "1,180",
        "شهادة ادخار - سعر تجريبي",
        "ناقص",
        "—",
        "الملف اللي مع المستخدم مفيهوش جدول أسعار.",
        "فيه أكتر من قيمة متعارضة لنفس البند.",
    ):
        assert expected in gaps_section


def test_report_with_no_gaps_says_so():
    payload = sample_payload()
    payload["figures"] = [payload["figures"][0]]
    payload["charts"] = []
    html = report.render_html(payload)
    gaps_section = html.split('<section class="gaps" id="data-gaps">', 1)[1].split(
        "</section>", 1
    )[0]
    assert "مفيش فجوات بيانات مسجلة في التقرير ده." in gaps_section
    assert "الرسوم البيانية" in html
    assert "مفيش بيانات كفاية للرسم البياني" in html
    assert "<svg " not in html


def test_report_escapes_all_dynamic_text_and_dollar_signs():
    payload = sample_payload()
    payload["title"] = '<script>alert("t")</script> $title'
    payload["summary"] = ['<b>ملخص</b> & $100']
    payload["sections"] = [
        {
            "heading": '<img src=x onerror="h">',
            "paragraphs": ["فقرة <script>p</script>"],
            "bullets": ["بند $bullet"],
        }
    ]
    payload["figures"][0]["label"] = '<i>رقم</i>'
    payload["risks"] = ["خطر <script>r</script>"]
    payload["terms"] = [{"term": "<u>مصطلح</u>", "explanation": "<script>e</script>"}]
    payload["sources"][0]["title"] = '<script>s</script>'
    payload["charts"][0]["title"] = '<script>c</script>'

    html = report.render_html(payload)
    assert "<script>" not in html
    assert "<img" not in html
    assert "<b>" not in html
    assert "<i>" not in html
    assert "<u>" not in html
    for expected in (
        "&lt;script&gt;alert(&quot;t&quot;)&lt;/script&gt; $title",
        "&lt;b&gt;ملخص&lt;/b&gt; &amp; $100",
        "&lt;img src=x onerror=&quot;h&quot;&gt;",
        "بند $bullet",
        "&lt;i&gt;رقم&lt;/i&gt;",
        "&lt;u&gt;مصطلح&lt;/u&gt;",
        "&lt;script&gt;c&lt;/script&gt;",
    ):
        assert expected in html


def test_load_report_file_accepts_utf8_bom(tmp_path):
    payload = sample_payload()
    path = tmp_path / "report.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8-sig")
    loaded = report.load_report_file(path)
    assert loaded["title"] == payload["title"]


@pytest.mark.parametrize(
    ("mutate", "expected_error"),
    [
        (lambda p: p.pop("title"), "title is required"),
        (lambda p: p.__setitem__("title", "   "), "title is required"),
        (lambda p: p.__setitem__("as_of", "2026-02-30"), "as_of must be a YYYY-MM-DD date"),
        (lambda p: p.pop("summary"), "summary must be a list with at least one entry"),
        (lambda p: p.__setitem__("summary", []), "summary must not be empty"),
        (lambda p: p.__setitem__("summary", ["نص", ""]), "summary[1] must be a non-empty string"),
        (lambda p: p.pop("risks"), "risks must be a list with at least one entry"),
        (lambda p: p.__setitem__("risks", [3]), "risks[0] must be a non-empty string"),
        (lambda p: p.__setitem__("sections", "نص"), "sections must be a list"),
        (lambda p: p.__setitem__("sections", [{}]), "sections[0].heading is required"),
        (
            lambda p: p.__setitem__("sections", [{"heading": "عنوان", "paragraphs": [""]}]),
            "sections[0].paragraphs[0] must be a non-empty string",
        ),
        (
            lambda p: p.__setitem__("terms", [{"term": "كلمة"}]),
            "terms[0].explanation is required",
        ),
        (lambda p: p.__setitem__("terms", ["نص"]), "terms[0] must be an object"),
        (lambda p: p.__setitem__("charts", "رسم"), "charts must be a list"),
        (
            lambda p: p["charts"][0].__setitem__("type", "bubble"),
            "charts[0].type must be 'bar', 'line', or 'pie'",
        ),
        (
            lambda p: p["charts"][0].__setitem__("values", [1]),
            "charts[0].values must match labels length",
        ),
        (
            lambda p: p["charts"][0].__setitem__("values", [True, 1]),
            "charts[0].values must contain finite numbers",
        ),
        (
            lambda p: p["charts"][0].__setitem__("values", ["1", 2]),
            "charts[0].values must contain finite numbers",
        ),
        (
            lambda p: p["charts"][0].__setitem__("source_id", "S9"),
            "charts[0].source_id 'S9' is not in sources",
        ),
        (
            lambda p: p["charts"][0].pop("unit"),
            "charts[0].unit is required",
        ),
        (
            lambda p: p["charts"][0].__setitem__("as_of", "bad-date"),
            "charts[0].as_of must be a YYYY-MM-DD date",
        ),
        (
            lambda p: p["charts"][0].__setitem__("labels", []),
            "charts[0].labels must be a non-empty list",
        ),
        (
            lambda p: p["figures"][0].__setitem__("value", None),
            "figures[0].value must be a finite number",
        ),
        (
            lambda p: p["sources"][0].__setitem__("url", "ftp://example.org/x"),
            "sources[0].url must be a full http(s) link",
        ),
    ],
)
def test_invalid_report_fields_raise_validation_error(mutate, expected_error):
    payload = sample_payload()
    mutate(payload)
    with pytest.raises(ValidationError) as excinfo:
        report.render_html(payload)
    assert expected_error in excinfo.value.errors


def test_report_must_be_an_object():
    with pytest.raises(ValidationError) as excinfo:
        report.validate_document(["not", "an", "object"])
    assert "report must be an object" in excinfo.value.errors


def test_installed_browser_path_prefers_existing_chrome_or_edge(tmp_path, monkeypatch):
    chrome = tmp_path / "chrome.exe"
    chrome.write_bytes(b"")
    edge = tmp_path / "msedge.exe"
    edge.write_bytes(b"")
    monkeypatch.setattr(
        report,
        "_candidate_browser_paths",
        lambda: [tmp_path / "missing.exe", chrome, edge],
    )
    assert report.installed_browser_path() == chrome
    monkeypatch.setattr(
        report, "_candidate_browser_paths", lambda: [tmp_path / "missing.exe"]
    )
    assert report.installed_browser_path() is None


def _patch_fake_playwright(monkeypatch, launch):
    import types

    class FakePlaywright:
        def __init__(self):
            self.chromium = types.SimpleNamespace(launch=launch)

    class SyncPlaywright:
        def __enter__(self):
            return FakePlaywright()

        def __exit__(self, *args):
            return False

    sync_api = types.ModuleType("playwright.sync_api")
    sync_api.sync_playwright = lambda: SyncPlaywright()
    package = types.ModuleType("playwright")
    package.__path__ = []
    package.sync_api = sync_api
    monkeypatch.setitem(sys.modules, "playwright", package)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", sync_api)


def test_render_pdf_uses_installed_chrome_first(tmp_path, monkeypatch):
    browser_path = tmp_path / "chrome.exe"
    browser_path.write_bytes(b"")
    seen: dict[str, str] = {}

    class Page:
        def set_content(self, html, wait_until=None):
            assert "<!DOCTYPE html>" in html

        def pdf(self, **kwargs):
            Path(kwargs["path"]).write_bytes(b"%PDF-fake")

    class Browser:
        def new_page(self):
            return Page()

        def close(self):
            pass

    def launch(**kwargs):
        seen.update(kwargs)
        return Browser()

    _patch_fake_playwright(monkeypatch, launch)
    monkeypatch.setattr(report, "installed_browser_path", lambda: browser_path)
    target = tmp_path / "out.pdf"
    result = report.render_pdf(sample_payload(), target)
    assert result == target
    assert seen == {"executable_path": str(browser_path)}
    assert target.read_bytes().startswith(b"%PDF-")


def test_render_pdf_asks_before_downloading_chromium(tmp_path, monkeypatch):
    def launch(**kwargs):
        raise RuntimeError("Executable doesn't exist")

    _patch_fake_playwright(monkeypatch, launch)
    monkeypatch.setattr(report, "installed_browser_path", lambda: None)
    target = tmp_path / "out.pdf"
    with pytest.raises(report.ReportRenderError) as excinfo:
        report.render_pdf(sample_payload(), target)
    message = str(excinfo.value)
    assert "Ask the user" in message
    assert "playwright install chromium" in message
    assert not target.exists()


def test_render_pdf_without_playwright_reports_install_instructions(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright", None)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    target = tmp_path / "out.pdf"
    with pytest.raises(report.ReportRenderError) as excinfo:
        report.render_pdf(sample_payload(), target)
    message = str(excinfo.value)
    assert "Playwright" in message
    assert "pip install" in message
    assert not target.exists()


def test_render_pdf_validates_before_checking_playwright(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "playwright", None)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    payload = copy.deepcopy(sample_payload())
    payload["title"] = ""
    target = tmp_path / "out.pdf"
    with pytest.raises(ValidationError):
        report.render_pdf(payload, target)
    assert not target.exists()
