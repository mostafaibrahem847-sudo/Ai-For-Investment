"""PDF rendering test (requires Playwright, installed Chrome/Edge or Chromium, and pypdf).

Status: pytest passing (2026-12-25) in a temporary venv using installed Microsoft Edge;
manual Arabic/RTL page inspection was done separately.

Run:
    python -m pip install -r core/scripts/requirements.txt
    python -m pytest -q tests/test_pdf.py

When Playwright, a browser, or pypdf is missing, the test skips with the install
instruction. A passing structural check does not replace opening the PDF and
checking Arabic shaping, RTL tables, and charts visually.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai4i import report

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "sample_report.json"


def test_pdf_is_generated_and_readable(tmp_path):
    pytest.importorskip("playwright.sync_api")
    pypdf = pytest.importorskip("pypdf")

    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    out = tmp_path / "report.pdf"
    try:
        result = report.render_pdf(payload, out)
    except report.ReportRenderError as exc:
        message = str(exc)
        if any(
            word in message.lower()
            for word in ("playwright", "chromium", "executable", "browser")
        ):
            pytest.skip(message)
        raise

    assert result == out
    assert out.is_file()
    data = out.read_bytes()
    assert data.startswith(b"%PDF-")
    assert len(data) > 1000

    reader = pypdf.PdfReader(str(out))
    assert len(reader.pages) >= 1
    page_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    # Structural content checks; Arabic shaping needs a visual check.
    assert len(page_text.strip()) > 0
    assert "AI For Investment" in page_text
