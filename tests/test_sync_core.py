"""Tests for scripts/sync_core.py generated-copy syncing.

Status: pytest passing (2026-12-25).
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
    (core / "knowledge" / "notes").mkdir(parents=True)
    (core / "knowledge" / "notes" / "note.md").write_text(
        "---\nid: note\ntitle: Note\n---\n\nنص تجريبي.\n", encoding="utf-8"
    )
    (core / "knowledge" / "index.json").write_text(
        '{"version": 1, "books": []}\n', encoding="utf-8"
    )
    (core / "scripts" / "knowledge.py").write_text("print('cli')\n", encoding="utf-8")
    (core / "scripts" / "ai4i" / "knowledge.py").write_text(
        "KNOWLEDGE = True\n", encoding="utf-8"
    )
    (root / "resources").mkdir(parents=True)
    (root / "resources" / "README.md").write_text("free books\n", encoding="utf-8")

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
    assert not (skill / "resources").exists()
    assert (skill / "SKILL.md").read_text(encoding="utf-8") == original


def test_sync_copies_all_parts_and_skips_caches(fake_repo):
    module, skill, original = fake_repo
    assert module.sync(check=False) == []
    assert module.sync(check=True) == []
    assert (skill / "references" / "rules.txt").read_text(encoding="utf-8") == "rule text\n"
    assert (skill / "scripts" / "ai4i" / "calc.py").read_text(encoding="utf-8") == "x = 1\n"
    assert (skill / "assets" / "fonts" / "README.md").is_file()
    assert (skill / "resources" / "README.md").read_text(encoding="utf-8") == "free books\n"
    assert not (skill / "knowledge").exists()
    assert not (skill / "scripts" / "knowledge.py").exists()
    assert not (skill / "scripts" / "ai4i" / "knowledge.py").exists()
    assert not (skill / "scripts" / "__pycache__").exists()
    assert not list(skill.rglob("*.pyc"))
    assert (skill / "SKILL.md").read_text(encoding="utf-8") == original


def test_knowledge_files_ship_only_to_concept_skills(fake_repo):
    module, demo, _ = fake_repo
    concept = module.SKILLS_DIR / "explain-term"
    concept.mkdir()
    (concept / "SKILL.md").write_text(
        "---\nname: explain-term\ndescription: Demo\n---\n", encoding="utf-8"
    )
    assert module.sync(check=False) == []
    assert module.sync(check=True) == []
    for skill in (demo, concept):
        assert (skill / "references" / "rules.txt").is_file()
        assert (skill / "scripts" / "tool.py").is_file()
        assert (skill / "assets" / "style.css").is_file()
        assert (skill / "resources" / "README.md").is_file()
    assert not (demo / "knowledge").exists()
    assert not (demo / "scripts" / "knowledge.py").exists()
    assert not (demo / "scripts" / "ai4i" / "knowledge.py").exists()
    assert (concept / "knowledge" / "notes" / "note.md").is_file()
    assert (concept / "knowledge" / "index.json").is_file()
    assert (concept / "scripts" / "knowledge.py").is_file()
    assert (concept / "scripts" / "ai4i" / "knowledge.py").is_file()

    stale = demo / "knowledge" / "notes"
    stale.mkdir(parents=True)
    (stale / "leak.md").write_text("stale\n", encoding="utf-8")
    stale_cli = demo / "scripts" / "knowledge.py"
    stale_cli.write_text("stale\n", encoding="utf-8")
    problems = module.sync(check=True)
    assert any("unexpected:" in item and "leak.md" in item for item in problems)
    assert any("unexpected:" in item and "knowledge.py" in item for item in problems)
    module.sync(check=False)
    assert not (demo / "knowledge").exists()
    assert not stale_cli.exists()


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
    assert not any("missing resources directory:" in item for item in problems)


def test_missing_resources_reports_problem(fake_repo):
    module, _, _ = fake_repo
    (module.ROOT / "resources" / "README.md").unlink()
    (module.ROOT / "resources").rmdir()
    problems = module.sync(check=True)
    assert any("missing resources directory:" in item for item in problems)


def test_no_skills_is_an_error(fake_repo, monkeypatch, tmp_path):
    module, _, _ = fake_repo
    empty = tmp_path / "empty-skills"
    empty.mkdir()
    monkeypatch.setattr(module, "SKILLS_DIR", empty)
    assert module.sync(check=True) == [f"no skills found under {empty}"]
