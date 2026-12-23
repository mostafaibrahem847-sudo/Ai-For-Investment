"""Tests for scripts/sync_core.py generated-copy syncing.

Status: written, not tested (2026-12-23).
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SYNC_PATH = REPO / "scripts" / "sync_core.py"


def load_sync_module():
    spec = importlib.util.spec_from_file_location("sync_core", SYNC_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def fake_repo(tmp_path, monkeypatch):
    root = tmp_path
    core = root / "core"
    skills = root / "skills"
    (core / "references").mkdir(parents=True)
    (core / "scripts" / "ai4i").mkdir(parents=True)
    (core / "scripts" / "__pycache__").mkdir(parents=True)
    (core / "assets" / "fonts").mkdir(parents=True)
    (core / "references" / "rules.txt").write_text("rule text\n", encoding="utf-8")
    (core / "references" / "refusal.txt").write_text("رفض\n", encoding="utf-8")
    (core / "scripts" / "tool.py").write_text("print('tool')\n", encoding="utf-8")
    (core / "scripts" / "ai4i" / "calc.py").write_text("x = 1\n", encoding="utf-8")
    (core / "scripts" / "__pycache__" / "tool.cpython-314.pyc").write_bytes(b"cache")
    (core / "assets" / "style.css").write_text("body {}\n", encoding="utf-8")
    (core / "assets" / "fonts" / "README.md").write_text("fonts\n", encoding="utf-8")

    skill = skills / "demo"
    skill.mkdir(parents=True)
    original_skill_md = "---\nname: demo\ndescription: Demo\n---\n\n# Demo\n"
    (skill / "SKILL.md").write_text(original_skill_md, encoding="utf-8")

    module = load_sync_module()
    monkeypatch.setattr(module, "ROOT", root)
    monkeypatch.setattr(module, "CORE", core)
    monkeypatch.setattr(module, "SKILLS_DIR", skills)
    return module, skill, original_skill_md


def test_real_repository_copies_are_in_sync():
    module = load_sync_module()
    assert module.sync(check=True) == []


def test_check_reports_missing_without_writing(fake_repo):
    module, skill, original = fake_repo
    problems = module.sync(check=True)
    assert any("missing:" in item for item in problems)
    assert not (skill / "references").exists()
    assert not (skill / "scripts").exists()
    assert not (skill / "assets").exists()
    assert (skill / "SKILL.md").read_text(encoding="utf-8") == original


def test_sync_copies_all_parts_and_skips_caches(fake_repo):
    module, skill, original = fake_repo
    assert module.sync(check=False) == []
    assert module.sync(check=True) == []
    assert (skill / "references" / "rules.txt").read_text(encoding="utf-8") == "rule text\n"
    assert (skill / "scripts" / "ai4i" / "calc.py").read_text(encoding="utf-8") == "x = 1\n"
    assert (skill / "assets" / "fonts" / "README.md").is_file()
    assert not (skill / "scripts" / "__pycache__").exists()
    assert not list(skill.rglob("*.pyc"))
    assert (skill / "SKILL.md").read_text(encoding="utf-8") == original


def test_check_detects_out_of_date_copy_and_sync_fixes_it(fake_repo):
    module, skill, _ = fake_repo
    module.sync(check=False)
    target = skill / "references" / "rules.txt"
    target.write_text("stale\n", encoding="utf-8")
    problems = module.sync(check=True)
    assert any("out of date:" in item for item in problems)
    module.sync(check=False)
    assert target.read_text(encoding="utf-8") == "rule text\n"
    assert module.sync(check=True) == []


def test_check_detects_extra_copy_and_sync_removes_it(fake_repo):
    module, skill, _ = fake_repo
    module.sync(check=False)
    stale = skill / "scripts" / "stale.py"
    stale.write_text("old = True\n", encoding="utf-8")
    problems = module.sync(check=True)
    assert any("unexpected:" in item for item in problems)
    module.sync(check=False)
    assert not stale.exists()
    assert module.sync(check=True) == []


def test_missing_core_part_reports_problem(fake_repo):
    module, _, _ = fake_repo
    for path in sorted((module.CORE / "assets").rglob("*"), reverse=True):
        if path.is_file():
            path.unlink()
        elif path.is_dir():
            path.rmdir()
    (module.CORE / "assets").rmdir()
    problems = module.sync(check=True)
    assert "missing core directory: core/assets" in problems


def test_no_skills_is_an_error(fake_repo, monkeypatch, tmp_path):
    module, _, _ = fake_repo
    empty = tmp_path / "empty-skills"
    empty.mkdir()
    monkeypatch.setattr(module, "SKILLS_DIR", empty)
    assert module.sync(check=True) == [f"no skills found under {empty}"]
