# Architecture

Status: written, not tested (2026-12-23).

AI For Investment is one shared core plus six self-contained Agent Skills and thin
per-agent packaging. Repository docs are English only. Reports and replies to end
users are simple Egyptian Arabic.

## Layout

```text
core/
  references/   hard rules, exact refusal + disclaimer, data policy, schemas, layout
  scripts/      ai4i/ package, cbe_fetch.py, render_report.py, requirements.txt
  assets/       report.html, report.css, fonts/ (pending manual download)
skills/<id>/
  SKILL.md      hand-written skill instructions
  references/   generated copy of core/references/
  scripts/      generated copy of core/scripts/
  assets/       generated copy of core/assets/
scripts/sync_core.py   copies core/ into every skill; --check verifies
adapters/opencode/     thin OpenCode skill-registration plugin
plugin.json            portable Agent Plugins manifest (Codex and compatible clients)
.claude-plugin/plugin.json   Claude Code plugin manifest
package.json           Pi package manifest (pi.skills -> ./skills)
tests/                 pytest suite and synthetic fixtures
docs/                  this file, skills, agent formats, data sources, test plan
```

## Why generated copies are committed

Each agent loads a skill as a directory: `SKILL.md` plus the supporting files beside
it. Agents do not share a loader, so a skill cannot rely on `core/` being on disk or
in Python's import path. Every skill therefore carries copies of `references/`,
`scripts/`, and `assets/`, and refers to them relative to its own directory.

`core/` is the single source of truth. Edit `core/`, then run:

```powershell
python scripts/sync_core.py
python scripts/sync_core.py --check
```

`sync_core.py` copies every file except `__pycache__` and `.pyc`/`.pyo` caches. It
also removes files in generated directories that no longer exist in `core/`, and
`--check` fails on missing, changed, or unexpected files. Never hand-edit generated
copies.

## Runtime flow

1. **Router.** `skills/ai-for-investment/SKILL.md` checks for an advice request
   first. Advice wording gets only the exact refusal from `references/refusal.txt`
   and stops. Otherwise the router selects one specialist skill or reports an
   out-of-scope request.
2. **Workspace.** Specialists create a session workspace outside the repository.
   User files, `manifest.csv`, fetched text, `report.json`, and PDFs never enter
   git.
3. **Sources.** Only allowed sources: user files/text, manual news headlines as
   links, and live CBE public pages on request. EGX/NBE/FRA automated access is
   off; unofficial price sources are banned.
4. **Extract and confirm.** `ai4i/extract.py` proposes values from user files. The
   user confirms them before any calculation or report use. Missing values stay
   empty.
5. **Calculate.** `ai4i/calculators.py` computes every derived number. Models never
   do arithmetic or fill gaps.
6. **Report contract.** `report.json` follows `core/references/report-schema.json`
   and is validated by `ai4i/validate.py` for sources/figures plus `ai4i/report.py`
   for report-level fields and chart entries.
7. **Render.** `ai4i/report.py` renders escaped Arabic RTL HTML from
   `core/assets/report.html` and `report.css`, draws inline SVG charts with
   `ai4i/charts.py`, and puts the disclaimer from `disclaimer.txt` at the very
   start and very end. `render_pdf` converts the HTML with Playwright Chromium.
   `core/scripts/render_report.py` is the CLI.

## Python package boundaries

- `ai4i/validate.py` - source and figure rules only; usable without Playwright.
- `ai4i/manifest.py` - `manifest.csv` read/write and provenance gaps.
- `ai4i/extract.py` - deterministic extraction proposals and confirmation state.
- `ai4i/calculators.py` - Decimal financial and descriptive technical calculators.
- `ai4i/charts.py` - pure SVG strings; no external chart library.
- `ai4i/report.py` - report-level validation, HTML escaping, full HTML document,
  optional PDF conversion. `css` and `$content` are value-substituted after the
  template is parsed, so CSS or data containing `$` is safe. Only the template is
  a `string.Template`.
- `cbe_fetch.py` - conditional live CBE fetch; one URL per call; live `robots.txt`
  check; no cache; disabled by `AI4I_CBE_FETCH=0`; refuses non-CBE hosts.
- `render_report.py` - CLI wrapper around `report.render_report_file`.

Core scripts use only the Python standard library. PDF conversion needs `playwright`
and PDF tests use `pypdf`; both are listed in `core/scripts/requirements.txt` and
neither was installed during this untested pass.

## Failure behaviour

- Invalid data raises `ValidationError` with every problem listed; nothing is
  rendered or silently corrected.
- Missing Playwright or Chromium raises `ReportRenderError` with install commands;
  the CLI exits 1; no PDF path is claimed as written.
- Blocked or unavailable sources become `missing` figures with a reason and a data
  gap; nothing is guessed or bypassed.
- `AI4I_CBE_FETCH=0` makes CBE fetch fail closed with a clear message while reports
  continue without CBE data.

## Design constraints for future versions

Out-of-scope v2 items (single-company deep reports, company-vs-company comparisons,
Saudi/UAE markets) should be added as new skills plus new validators/calculators,
keeping the core rules, exact refusal/disclaimer strings, and the shared-core sync
mechanism intact. The six skills v1 list and per-skill triggers are in
`docs/skills.md`.
