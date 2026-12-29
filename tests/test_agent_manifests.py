"""Manifest contract tests for the shipped agent harnesses.

Status: pytest passing (2026-12-29).

These tests are offline checks of JSON syntax, shared metadata, paths, and the
closed Agent Plugins 1.0.0 schema fields. Live harness installs are recorded in
docs/agent-formats.md.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

EXPECTED_SKILLS = sorted(
    [
        "ai-for-investment",
        "explain-term",
        "learn-business",
        "market-overview",
        "nbe-products",
        "sharia-membership",
        "technical-analysis",
    ]
)

MANIFEST_PATHS = [
    "plugin.json",
    ".codex-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    ".cursor-plugin/plugin.json",
    ".factory-plugin/plugin.json",
    "gemini-extension.json",
    "qwen-extension.json",
    ".agents/plugins/marketplace.json",
    "package.json",
]


def load_json(relative_path: str) -> dict:
    return json.loads((REPO / relative_path).read_text(encoding="utf-8"))


def test_all_agent_manifests_are_valid_json_objects():
    for relative_path in MANIFEST_PATHS:
        path = REPO / relative_path
        assert path.is_file(), f"missing manifest: {relative_path}"
        data = load_json(relative_path)
        assert isinstance(data, dict), f"{relative_path} must contain a JSON object"


def test_shared_name_version_and_description():
    package = load_json("package.json")
    manifests = {
        path: load_json(path)
        for path in (
            "plugin.json",
            ".codex-plugin/plugin.json",
            ".claude-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
            ".factory-plugin/plugin.json",
            "gemini-extension.json",
            "qwen-extension.json",
        )
    }
    for path, manifest in manifests.items():
        assert manifest["name"] == package["name"] == "ai-for-investment", path
        assert manifest["version"] == package["version"], path
        if path != "qwen-extension.json":
            assert manifest["description"] == package["description"], path
    assert manifests[".codex-plugin/plugin.json"]["interface"]["displayName"]


def test_portable_plugin_manifest_uses_closed_1_0_0_schema_fields():
    plugin = load_json("plugin.json")
    allowed = {
        "$schema",
        "name",
        "version",
        "description",
        "author",
        "homepage",
        "repository",
        "license",
        "keywords",
        "extensions",
    }
    assert plugin["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert set(plugin) <= allowed, "Codex rejects Agent Plugins 1.1.0 fields"
    assert set(plugin["author"]) <= {"name", "email", "url"}


def test_codex_marketplace_and_manifests_resolve_shared_skills():
    marketplace = load_json(".agents/plugins/marketplace.json")
    codex = load_json(".codex-plugin/plugin.json")
    entries = marketplace["plugins"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["name"] == marketplace["name"] == "ai-for-investment"
    assert entry["source"] == {"source": "local", "path": "./"}
    assert (REPO / entry["source"]["path"]).resolve() == REPO
    assert entry["policy"] == {
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL",
    }
    skills_dir = (REPO / codex["skills"]).resolve()
    assert skills_dir == (REPO / "skills").resolve()
    found = sorted(path.parent.name for path in skills_dir.glob("*/SKILL.md"))
    assert found == EXPECTED_SKILLS
    assert codex["interface"]["websiteURL"] == codex["homepage"]


def test_npm_package_files_and_entry_points_exist():
    package = load_json("package.json")
    assert "pi-package" in package["keywords"]
    for relative_path in package["files"]:
        assert (REPO / relative_path).exists(), f"missing package.json files entry: {relative_path}"
    for manifest_path in MANIFEST_PATHS:
        root_entry = manifest_path.split("/", 1)[0]
        if root_entry != "package.json":
            assert root_entry in package["files"], f"{root_entry} missing from package.json files"
    assert package["pi"]["skills"] == ["./skills"]
    assert package["exports"] == {".": "./adapters/opencode/index.ts"}
    assert (REPO / package["exports"]["."]).is_file()
