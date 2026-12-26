@AGENTS.md

## Claude Code notes

- Contributor file only. Claude Code does not load a root `CLAUDE.md` as plugin context; runtime rules live in each `SKILL.md`. `claude plugin validate .` will warn about `CLAUDE.md` at the plugin root - that warning is expected.
- Claude plugin manifest: `.claude-plugin/plugin.json`. Validate with `claude plugin validate .` before shipping. This repository's Claude manifest and install path have not been tested yet (unverified; agent installs are tracked in Phase 7).
- Claude plugin skills can use `${CLAUDE_PLUGIN_ROOT}` for shared files, but we ship self-contained copies of `core/` inside every skill for portability across agents. Edit `core/` and run `python scripts/sync_core.py`.
- Repository docs and contributor chat are English only; product output to end users is simple Egyptian Arabic.
