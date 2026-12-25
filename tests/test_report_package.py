"""Tests for the report output folder builder and CLI.

Status: pytest passing (2026-12-25).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import build_report as cli
from ai4i import manifest, report, report_package
from ai4i.report_package import (
    ReportPackageError,
    build_report_package,
    report_slug,
    resolve_workspace,
)

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "sample_report.json"


def sample_payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def fake_pdf(payload, out_path):
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(b"%PDF-fake")
    return target


def test_report_folder_contains_html_pdf_data_and_manifest(tmp_path):
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    workspace = tmp_path / "workspace"
    folder = build_report_package(data, workspace, render_pdf_func=fake_pdf)
    expected = workspace / "نظرة-على-السوق-المصري-بيانات-تجريبية-2026-12-23"
    assert folder == expected.resolve()
    assert (folder / "html" / "index.html").is_file()
    assert (folder / "pdf" / f"{folder.name}.pdf").read_bytes() == b"%PDF-fake"
    assert (folder / "report.json").read_text(encoding="utf-8") == data.read_text(
        encoding="utf-8"
    )
    html = (folder / "html" / "index.html").read_text(encoding="utf-8")
    assert '<html lang="ar" dir="rtl">' in html
    assert "نظرة على السوق المصري - بيانات تجريبية" in html
    assert "Report folder" not in html


def test_report_folder_copies_manifest_rows(tmp_path):
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    source_manifest = tmp_path / "manifest.csv"
    rows = manifest.build_manifest(
        [
            {
                "file_name": "nbe.pdf",
                "title": "ملف البنك الأهلي",
                "url": "https://example.org/nbe",
                "accessed": "2026-12-23",
            }
        ]
    )
    manifest.write_manifest_csv(rows, source_manifest)
    workspace = tmp_path / "workspace"
    folder = build_report_package(
        data, workspace, manifest_path=source_manifest, render_pdf_func=fake_pdf
    )
    copied = manifest.read_manifest_csv(folder / "manifest.csv")
    assert copied == rows


def test_report_folder_writes_header_only_manifest_without_input(tmp_path):
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    folder = build_report_package(data, tmp_path / "workspace", render_pdf_func=fake_pdf)
    text = (folder / "manifest.csv").read_text(encoding="utf-8-sig")
    assert text.strip() == ",".join(manifest.MANIFEST_COLUMNS)


def test_report_name_option_is_sanitized_and_dated(tmp_path):
    assert report_slug("نظرة على السوق", "2026-12-23") == "نظرة-على-السوق-2026-12-23"
    assert (
        report_slug("تقرير: قطاع/البنوك؟", "2026-12-23", name="تقرير: قطاع/البنوك؟")
        == "تقرير-قطاع-البنوك-2026-12-23"
    )
    assert report_slug("اسم", "2026-12-23", name="اسم-2026-12-23") == "اسم-2026-12-23"
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    folder = build_report_package(
        data,
        tmp_path / "workspace",
        name="تقرير قطاع البنوك",
        render_pdf_func=fake_pdf,
    )
    assert folder.name == "تقرير-قطاع-البنوك-2026-12-23"


def test_report_workspace_inside_git_repo_is_refused(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    with pytest.raises(ReportPackageError) as excinfo:
        resolve_workspace(repo / "workspace")
    assert "outside any git repository" in str(excinfo.value)

    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(ReportPackageError):
        build_report_package(data, repo / "workspace", render_pdf_func=fake_pdf)
    assert not (repo / "workspace").exists()


def test_report_workspace_env_override(tmp_path, monkeypatch):
    workspace = tmp_path / "env-workspace"
    monkeypatch.setenv("AI4I_WORKSPACE", str(workspace))
    assert resolve_workspace() == workspace.resolve()


def test_invalid_report_writes_nothing(tmp_path):
    data = tmp_path / "report.json"
    payload = sample_payload()
    payload["sources"] = []
    data.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    workspace = tmp_path / "workspace"
    with pytest.raises(Exception):
        build_report_package(data, workspace, render_pdf_func=fake_pdf)
    assert not workspace.exists()


def test_pdf_failure_keeps_html_and_reports_folder(tmp_path):
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    workspace = tmp_path / "workspace"

    def failing_pdf(payload, out_path):
        raise report.ReportRenderError("no browser available")

    with pytest.raises(ReportPackageError) as excinfo:
        build_report_package(data, workspace, render_pdf_func=failing_pdf)
    message = str(excinfo.value)
    folder = workspace / "نظرة-على-السوق-المصري-بيانات-تجريبية-2026-12-23"
    assert str(folder) in message
    assert "no browser available" in message
    assert (folder / "html" / "index.html").is_file()
    assert not (folder / "pdf" / f"{folder.name}.pdf").exists()


def test_cli_prints_full_folder_path(tmp_path, monkeypatch, capsys):
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    workspace = tmp_path / "workspace"
    monkeypatch.setattr(report, "render_pdf", fake_pdf)
    code = cli.main(["--data", str(data), "--workspace", str(workspace)])
    assert code == 0
    out = capsys.readouterr().out
    folder = workspace.resolve() / "نظرة-على-السوق-المصري-بيانات-تجريبية-2026-12-23"
    assert f"Report folder: {folder}" in out
    assert f"HTML: {folder / 'html' / 'index.html'}" in out
    assert f"PDF: {folder / 'pdf' / (folder.name + '.pdf')}" in out
    assert (folder / "html" / "index.html").is_file()


def test_cli_rejects_git_workspace_with_exit_one(tmp_path, capsys):
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    data = tmp_path / "report.json"
    data.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    code = cli.main(["--data", str(data), "--workspace", str(repo)])
    assert code == 1
    err = capsys.readouterr().err
    assert "Report package failed:" in err
    assert "outside any git repository" in err
