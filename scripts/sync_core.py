#!/usr/bin/env python3
"""Copy shared core/ files and root resources/ into every skill, or verify with --check.

Status: pytest passing; --check clean (2026-12-26); resources/ copy added 2026-12-29.

Each skill is self-contained: skills/<id>/scripts, skills/<id>/references,
skills/<id>/assets, and skills/<id>/resources are generated from core/ and the
repository-root resources/. Concept/report-term skills also get skills/<id>/knowledge
and the knowledge scripts. Never edit those copies by hand.
"""

from __future__ import annotations

import argparse
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core"
SKILLS_DIR = ROOT / "skills"
PARTS = ("references", "scripts", "assets", "knowledge", "resources")
# Knowledge files ship only to skills that explain concepts or write report terms.
KNOWLEDGE_SKILLS = {
    "explain-term",
    "market-overview",
    "nbe-products",
    "sharia-membership",
    "technical-analysis",
}
KNOWLEDGE_SCRIPT_FILES = {Path("ai4i/knowledge.py"), Path("knowledge.py")}
IGNORE_NAMES = {"__pycache__", ".DS_Store", "Thumbs.db"}
IGNORE_SUFFIXES = {".pyc", ".pyo"}


def _ignored(path: Path) -> bool:
    return path.name in IGNORE_NAMES or path.suffix in IGNORE_SUFFIXES


def _files(base: Path) -> dict[Path, Path]:
    """Map relative path to source file for every tracked-eligible file."""
    if not base.is_dir():
        return {}
    found: dict[Path, Path] = {}
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(base)
        if any(_ignored(part) for part in (rel, *rel.parents)):
            continue
        found[rel] = path
    return found


def _skill_dirs() -> list[Path]:
    if not SKILLS_DIR.is_dir():
        return []
    return sorted(
        path
        for path in SKILLS_DIR.iterdir()
        if path.is_dir() and (path / "SKILL.md").is_file()
    )


def sync(check: bool = False) -> list[str]:
    """Copy or check generated copies. Return a list of problems."""
    problems: list[str] = []
    skills = _skill_dirs()
    if not skills:
        return [f"no skills found under {SKILLS_DIR}"]

    for part in PARTS:
        source_dir = ROOT / "resources" if part == "resources" else CORE / part
        if not source_dir.is_dir():
            if part == "resources":
                problems.append(f"missing resources directory: {source_dir}")
            else:
                problems.append(f"missing core directory: core/{part}")
            continue
        expected_all = _files(source_dir)
        for skill in skills:
            dest_dir = skill / part
            if part == "knowledge":
                expected = (
                    expected_all if skill.name in KNOWLEDGE_SKILLS else {}
                )
            elif part == "scripts" and skill.name not in KNOWLEDGE_SKILLS:
                expected = {
                    rel: source
                    for rel, source in expected_all.items()
                    if rel not in KNOWLEDGE_SCRIPT_FILES
                }
            else:
                expected = expected_all
            actual = _files(dest_dir)
            for rel, source in expected.items():
                dest = dest_dir / rel
                if rel not in actual:
                    if check:
                        problems.append(f"missing: {dest.relative_to(ROOT)}")
                    else:
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source, dest)
                elif not filecmp.cmp(source, dest, shallow=False):
                    if check:
                        problems.append(f"out of date: {dest.relative_to(ROOT)}")
                    else:
                        shutil.copy2(source, dest)
            for rel in sorted(set(actual) - set(expected)):
                stale = dest_dir / rel
                if check:
                    problems.append(f"unexpected: {stale.relative_to(ROOT)}")
                else:
                    stale.unlink()
    if not check:
        for skill in skills:
            for part in PARTS:
                dest_dir = skill / part
                if not dest_dir.is_dir():
                    continue
                for path in sorted(dest_dir.rglob("*"), reverse=True):
                    if path.is_dir() and not any(path.iterdir()):
                        path.rmdir()
                if not any(dest_dir.iterdir()):
                    dest_dir.rmdir()
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Copy core/ and resources/ into every skill, or verify with --check."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify generated copies without writing anything",
    )
    args = parser.parse_args(argv)
    problems = sync(check=args.check)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        if args.check:
            print(
                "Generated skill copies are out of date. "
                "Run: python scripts/sync_core.py",
                file=sys.stderr,
            )
        return 1
    if args.check:
        print("Generated skill copies are up to date.")
    else:
        print("Copied core/ and resources/ into every skill.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
