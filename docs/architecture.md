# Architecture

Status: v0.2.0 tested before the global country update (2026-12-29: pytest 441 passed, interactive report and learn-business pages clicked through and viewed in installed Chrome at desktop and mobile sizes, 3-page sample PDF visually checked; the enriched 5-page sample PDF was generated and page-count checked, not visually re-checked). The global country question/browser research path and the free-books/book-first workflow were added 2026-12-29; pytest was not available to re-run them, while `sync_core.py --check` and live catalog links were verified. Install/list paths tested with OpenCode 2.6.7, Codex CLI 0.164.0, Qwen Code 0.15.11 (link), and Pi 1.12.0; Claude Code, Gemini CLI, Grok Build/Cursor, Factory Droid, GitHub Copilot CLI, OpenClaw, and live LLM behavior are not verified here.

AI For Investment is one shared core plus seven self-contained Agent Skills and thin
per-agent packaging. It asks the user's country of residence, uses Egypt-specific
skills for Egypt and a browser-driven official-source research path for every other
country, and for explanatory questions answers from a catalog of free books first,
showing a short original excerpt before a simple explanation. Repository docs are
English only. Reports and replies to end users are simple Egyptian Arabic.

## Layout

```text
core/
  references/   hard rules, exact refusal + disclaimer, country research path, book workflow, data policy, knowledge policy, schemas, layout
  scripts/      ai4i/ package, cbe_fetch.py, render_report.py, build_report.py, knowledge.py, learn_business.py, requirements.txt
  knowledge/    shipped concept notes (21) and generated index.json
  assets/       report.html, report-interactive.{html,css,js}, learn-business.{html,css,js}, report.css, fonts/ (Noto Naskh Arabic Regular/Bold + OFL.txt)
resources/
  README.md     free-books catalog: links, descriptions, licence notes (no book files)
skills/<id>/
  SKILL.md      hand-written skill instructions
  curriculum.json  hand-written lessons for learn-business only
  references/   generated copy of core/references/
  scripts/      generated copy of core/scripts/
  assets/       generated copy of core/assets/
  knowledge/    generated copy of core/knowledge/ for concept-explaining skills only
  resources/    generated copy of the root resources/ free-books catalog
scripts/sync_core.py   copies core/ and resources/ into skills; --check verifies
adapters/opencode/     thin OpenCode skill-registration plugin
plugin.json            portable Agent Plugins 1.0.0 manifest (Codex, Copilot, Grok, OpenClaw)
.codex-plugin/plugin.json    Codex native/compatibility manifest
.claude-plugin/plugin.json   Claude Code plugin manifest (also Copilot legacy fallback)
.cursor-plugin/plugin.json   Grok Build / Cursor native manifest
.factory-plugin/plugin.json  Factory Droid native manifest
gemini-extension.json  Gemini CLI extension manifest
qwen-extension.json    Qwen Code extension manifest
.agents/plugins/marketplace.json  Codex repository marketplace entry
package.json           Pi and OpenCode package manifest (pi.skills -> ./skills; exports adapters/opencode)
tests/                 pytest suite and synthetic fixtures
docs/                  this file, skills, knowledge, agent formats, data sources, test plan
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

`sync_core.py` copies every file except `__pycache__` and `.pyc`/`.pyo` caches,
with one exception: `core/knowledge/`, `scripts/knowledge.py`, and
`scripts/ai4i/knowledge.py` are copied only into skills that explain concepts or
write report `terms` (`explain-term`, `market-overview`, `nbe-products`,
`sharia-membership`, `technical-analysis`); the router does not receive them. The
repository-root `resources/` catalog is copied to every skill as `resources/`. It
also removes files in generated directories that no longer exist in the source, and
`--check` fails on missing, changed, or unexpected files. Never hand-edit generated
copies.

## Runtime flow

1. **Router.** `skills/ai-for-investment/SKILL.md` checks for an advice request
   first. Advice wording gets only the exact refusal from `references/refusal.txt`
   and stops. Otherwise it asks the user's country of residence once per session
   (in session memory only), then selects one Egypt specialist skill, reports an
   out-of-scope request, handles free-book catalog/download requests, or follows
   `references/country-research.md` with browser research for any other country.
2. **Workspace.** Specialists create a session workspace outside the repository.
   User files, `manifest.csv`, fetched text, `report.json`, and PDFs never enter
   git. Country research plans default to a compact chat reply; any optional report
   folder still lives outside the repository.
3. **Sources.** Egypt sources remain limited to user files/text, manual news
   headlines as links, and live CBE public pages on request; EGX/NBE/FRA automated
   access is off. Non-Egypt country research uses the browser on official public
   pages only (central bank, regulator, exchange/depository, tax, statistics,
   protection scheme), one page at a time, citing link and access date. Unofficial
   price sources are banned everywhere.
4. **Extract and confirm.** `ai4i/extract.py` proposes values from user files. The
   user confirms them before any calculation or report use. Missing values stay
   empty.
5. **Calculate.** `ai4i/calculators.py` computes every derived number. Models never
   do arithmetic or fill gaps.
6. **Report contract.** `report.json` follows `core/references/report-schema.json`
   and is validated by `ai4i/validate.py` for sources/figures plus `ai4i/report.py`
   for report-level fields and chart entries.
7. **Book-first knowledge.** Explanatory questions follow
   `core/references/book-workflow.md`: search the free-books catalog in
   `resources/README.md`, open the relevant passage from the official free link at
   runtime, show a short verbatim excerpt first, then explain simply in Egyptian
   Arabic with title, link, and access date; search online only when no catalog book
   answers. Downloaded books, fetched text, and excerpts stay outside the repo.
   Supplementary concept notes and the optional local library follow
   `core/references/knowledge-policy.md`. `ai4i/knowledge.py` searches the shipped
   notes (`core/knowledge/`) and an optional user-owned Markdown library outside the
   repo, treating all book/note text as untrusted data and never as current market
   data. Report `terms[]` stays `{term, explanation}` with no `attribution` field in
   v1.
8. **Render.** `ai4i/report.py` renders escaped Arabic RTL HTML: static
   `report.html` + `report.css` for PDF, and self-contained offline
   `report-interactive.html` + inline CSS/JS for `html/index.html`. Inline SVG
   bar, line, and pie charts (single or multi-series) come from `ai4i/charts.py`;
   optional concept diagrams must be marked `hypothetical: true`. The disclaimer
   from `disclaimer.txt` is at the very start and very end. `render_pdf`
   converts the static HTML through Playwright using an installed Chrome or Edge
   first (and asks before downloading Chromium). `core/scripts/render_report.py`
   renders a PDF to an explicit path. `core/scripts/build_report.py` (via
   `ai4i/report_package.py`) creates the full `<workspace>/<report-name-date>/`
   folder outside any git repository with `html/index.html`, `pdf/`,
   `report.json`, and `manifest.csv`, and prints the full folder path.
9. **Learn business.** `core/scripts/learn_business.py`
   validates `skills/learn-business/curriculum.json` and renders the offline RTL
   learning page from `learn-business.{html,css,js}` assets outside any git
   repository. Quiz scoring, level unlocking, and skipping run in the inline page
   script; progress saves to `localStorage` with an in-session fallback.

## Python package boundaries

- `ai4i/validate.py` - source and figure rules only; usable without Playwright.
- `ai4i/manifest.py` - `manifest.csv` read/write and provenance gaps.
- `ai4i/extract.py` - deterministic extraction proposals and confirmation state.
- `ai4i/calculators.py` - Decimal financial and descriptive technical calculators.
- `ai4i/charts.py` - pure SVG strings; no external chart library.
- `ai4i/knowledge.py` - local Markdown knowledge library and shipped concept notes;
  build/search/show; refuses library paths inside git repositories; treats text as
  data, never instructions. `knowledge.py` is its CLI.
- `ai4i/report.py` - report-level validation, HTML escaping, static PDF HTML and
  interactive offline HTML documents, optional PDF conversion. `css`, `script`,
  and `$content` are value-substituted after the template is parsed, so CSS or
  data containing `$` is safe. Only the template is a `string.Template`.
- `cbe_fetch.py` - conditional live CBE fetch; one URL per call; live `robots.txt`
  check; no cache; disabled by `AI4I_CBE_FETCH=0`; refuses non-CBE hosts.
- `render_report.py` - CLI wrapper around `report.render_report_file`.
- `ai4i/report_package.py` - output folder builder; refuses git workspaces; writes data, manifest, HTML, PDF.
- `build_report.py` - CLI wrapper around `report_package.build_report_package`; prints the full folder path.
- `knowledge.py` - CLI wrapper around `ai4i.knowledge` (`build`, `build-notes`,
  `search`, `show`).
- `learn_business.py` - curriculum validator and offline learning-page renderer
  (writes outside git repositories); CLI `--data curriculum.json --out <workspace>/learn-business.html`.

Core scripts use only the Python standard library. PDF conversion needs `playwright`
and PDF tests use `pypdf`; both are listed in `core/scripts/requirements.txt` and
were installed in a temporary venv outside the repo for the 2026-12-25 test run
(not vendored here).

## Failure behaviour

- Invalid data raises `ValidationError` with every problem listed; nothing is
  rendered or silently corrected.
- Missing Playwright, an installed Chrome/Edge browser, or Chromium raises
  `ReportRenderError`; if Playwright is missing the error asks the user before
  installing it or downloading Chromium; the CLI exits 1 and no PDF path is claimed
  as written.
- A library path inside a git repository raises `KnowledgeError`; no index is
  written or read there. Missing/invalid note or library files raise
  `KnowledgeError` without inventing content.
- Blocked or unavailable sources become `missing` figures with a reason and a data
  gap; nothing is guessed or bypassed.
- `AI4I_CBE_FETCH=0` makes CBE fetch fail closed with a clear message while reports
  continue without CBE data.

## Design constraints for future versions

Out-of-scope v2 items (single-company deep reports, company-vs-company comparisons,
per-country specialist report folders with local validators/calculators) should be
added as new skills plus new validators/calculators, keeping the core rules, exact
refusal/disclaimer strings, and the shared-core sync mechanism intact. Non-Egypt
countries currently use the browser-driven country research path in
`core/references/country-research.md`. The seven skills v1 list and per-skill
triggers are in `docs/skills.md`.
