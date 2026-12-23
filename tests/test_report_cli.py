"""CLI tests for core/scripts/render_report.py.

Status: written, not tested (2026-12-23).

The success-path test replaces render_report_file so no Playwright install is
needed; the real PDF conversion is covered by tests/test_pdf.py.
"""

from __future__ import annotations

import json
from pathlib import Path

import render_report as cli

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "tests" / "fixtures" / "sample_report.json"


def test_cli_missing_data_file_returns_one(tmp_path, capsys):
    code = cli.main(
        [
            "--data",
            str(tmp_path / "missing.json"),
            "--out",
            str(tmp_path / "out.pdf"),
        ]
    )
    assert code == 1
    captured = capsys.readouterr()
    assert "Report render failed:" in captured.err
    assert not (tmp_path / "out.pdf").exists()


def test_cli_invalid_json_returns_one(tmp_path, capsys):
    data = tmp_path / "report.json"
    data.write_text("{not json", encoding="utf-8")
    code = cli.main(["--data", str(data), "--out", str(tmp_path / "out.pdf")])
    assert code == 1
    assert "Report render failed:" in capsys.readouterr().err
    assert not (tmp_path / "out.pdf").exists()


def test_cli_invalid_payload_returns_one(tmp_path, capsys):
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["sources"] = []
    data = tmp_path / "report.json"
    data.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    out = tmp_path / "out.pdf"
    code = cli.main(["--data", str(data), "--out", str(out)])
    assert code == 1
    err = capsys.readouterr().err
    assert "Report render failed:" in err
    assert "source_id" in err
    assert not out.exists()


def test_cli_success_delegates_to_renderer(tmp_path, monkeypatch, capsys):
    seen: dict[str, str] = {}

    def fake_render(data_path, out_path):
        seen["data"] = str(data_path)
        seen["out"] = str(out_path)
        out = Path(out_path)
        out.write_bytes(b"%PDF-fake")
        return out

    monkeypatch.setattr(cli, "render_report_file", fake_render)
    data = tmp_path / "report.json"
    out = tmp_path / "report.pdf"
    code = cli.main(["--data", str(data), "--out", str(out)])
    assert code == 0
    assert seen == {"data": str(data), "out": str(out)}
    captured = capsys.readouterr()
    assert f"Report written: {out}" in captured.out
    assert captured.err == ""


def test_cli_requires_data_and_out_arguments(capsys):
    try:
        cli.main([])
    except SystemExit as exc:
        assert exc.code == 2
    else:
        raise AssertionError("argparse should exit when required arguments are missing")
    assert "usage:" in capsys.readouterr().err.lower()
