@AGENTS.md

## Claude Code notes

- Contributor file only. Claude Code does not load a root `CLAUDE.md` as plugin context; runtime rules live in each `SKILL.md`. `claude plugin validate .` will warn about `CLAUDE.md` at the plugin root - that warning is expected.
- Claude plugin manifest: `.claude-plugin/plugin.json`. Validate with `claude plugin validate .` before shipping. The Claude Code CLI was not installed in this environment, so validation and live load remain unverified; see `docs/agent-formats.md`. Other shipped harness manifests: root `plugin.json` (Agent Plugins 1.0.0), `.codex-plugin/plugin.json`, `.cursor-plugin/plugin.json`, `.factory-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `gemini-extension.json`, `qwen-extension.json`, and `package.json`.
- Claude plugin skills can use `${CLAUDE_PLUGIN_ROOT}` for shared files, but we ship self-contained copies of `core/` inside every skill for portability across agents. Edit `core/` and run `python scripts/sync_core.py`.
- Repository docs and contributor chat are English only; product output to end users is simple Egyptian Arabic.
