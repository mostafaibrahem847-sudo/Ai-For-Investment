# AI For Investment

> **Status:** v0.2.0 complete (2026-12-26: pytest 436 passed, sync check clean, earlier 3-page sample PDF visually checked, report HTML and learn-business page clicked through and viewed in installed Chrome at desktop and mobile sizes; the enriched 5-page sample PDF was generated and page-count checked, not visually re-checked). OpenCode plugin update verified; Claude Code, Codex, and Pi installs, live LLM behavior, and live agent behavior are not verified yet; one live CBE request was blocked by its WAF and treated as blocked data. See `PROGRESS.md`.

Open-source Agent Skills that help people explore and understand the Egyptian market through sourced, plain Egyptian Arabic reports. **Analysis and education only - never investment advice.**

- Works as a plugin package for **OpenCode**, **Claude Code**, **Codex**, and **Pi** from one shared set of seven skills.
- Free and open source (MIT). Repository docs are English only; reports and replies to end users are simple Egyptian Arabic.
- Every number needs a source, link, and date. Calculations are done by scripts, never by the model's mental math.
- Missing, old, or conflicting data is shown clearly instead of being guessed or hidden.

## What is in v1

| Skill | What it does |
| --- | --- |
| `ai-for-investment` | Router. Refuses buy/sell/allocate questions with the exact Arabic refusal, then routes to the right specialist skill. |
| `market-overview` | Egyptian market or sector overview, neutral comparison of stocks/gold/silver/certificates/funds, official headlines as links, optional CBE fetch. Produces a report folder (interactive offline HTML + PDF). |
| `nbe-products` | Explains NBE certificates and NBE fund prices from user-supplied files. **NBE only - not the whole market.** Produces a report folder (interactive offline HTML + PDF). |
| `sharia-membership` | Checks whether a stock is in the official EGX33 Shariah index using a user-supplied official list only. Not a fatwa; no private screening calculation. |
| `technical-analysis` | Descriptive-only review of a user-supplied price history file with scripted indicators. No signals, no live prices. Produces a report folder (interactive offline HTML + PDF). |
| `explain-term` | Chat-only explanation of one term in Egyptian Arabic, grounded in 21 original shipped concept notes or an optional local Markdown library, with a clearly labelled hypothetical example. No report folder or PDF. |
| `learn-business` | Three-level business basics course (8 original lessons: business model, revenue and cost, profit, cash flow, break-even, financial statements, debt, market and competition) with interactive diagrams, labelled hypothetical examples, quizzes, level unlock or skip, and saved progress in an offline HTML page. |

Out of scope for v1: single-company deep reports, company-vs-company comparisons, Saudi/UAE markets, live single-stock prices, EGX automated access, listed EGX funds such as KASAB, non-NBE banks/funds, and manual news summaries.

## Repository layout

```text
AGENTS.md / CLAUDE.md      contributor and agent instructions
plugin.json                Agent Plugins / Codex portable manifest
.claude-plugin/plugin.json Claude Code manifest
package.json               Pi and OpenCode package manifest (exports adapters/opencode)
core/                      single source: references, scripts, knowledge notes, report assets
scripts/sync_core.py       copies core/ into skills (knowledge only to concept skills); --check verifies
skills/                    seven self-contained skills with generated copies (learn-business adds curriculum.json)
adapters/opencode/         thin OpenCode skill registration adapter (exported from root package)
tests/                     automated tests and synthetic fixtures
docs/                      architecture, skills, knowledge, agent formats, sources, test plan
```

`docs/architecture.md` explains the shared-core design and why generated copies are committed. `docs/knowledge.md` covers the shipped concept notes and optional local Markdown library. Never edit generated copies inside `skills/<id>/scripts`, `skills/<id>/references`, `skills/<id>/assets`, or `skills/<id>/knowledge`; edit `core/` and run:

```powershell
python scripts/sync_core.py
python scripts/sync_core.py --check
```

## Dependencies

Core data scripts and the knowledge library use only the Python standard library (Python 3.10+; developed against Python 3.14). PDF rendering drives an installed Google Chrome or Microsoft Edge first through Playwright; if neither is installed and Playwright Chromium is missing, the renderer raises an error asking the user before downloading anything. The 2026-12-25 test run used a temporary virtual environment outside this repo (pytest 9.2.0, playwright 1.66.1, pypdf 7.4.2) and converted with installed Microsoft Edge; nothing was installed into the repository. To set up your own environment:

```powershell
python -m pytest --version   # install if missing: python -m pip install pytest
# Ask the user before installing Playwright/pypdf:
python -m pip install -r core/scripts/requirements.txt
# Only if no installed Chrome or Edge exists, and with the user's permission:
python -m playwright install chromium
```

`core/scripts/requirements.txt` lists `playwright` (HTML-to-PDF through installed Chrome/Edge or Chromium) and `pypdf` (PDF test inspection).

## Fonts

Noto Naskh Arabic Regular and Bold plus their licence are included under the SIL Open Font License 1.1:

- `core/assets/fonts/NotoNaskhArabic-Regular.ttf`
- `core/assets/fonts/NotoNaskhArabic-Bold.ttf`
- `core/assets/fonts/OFL.txt`

`report.py` embeds the fonts in the report HTML and no font download is needed. The rendered sample PDF was visually checked on 2026-12-24 (all three pages) and page 2 again on 2026-12-25 after the line-chart label fix; Arabic shaping, RTL layout, tables, and charts looked correct. Re-render and inspect by eye after changing fonts or templates.

## Generate a report folder

Skills build a validated `report.json` in a session workspace outside this repository, then run:

```powershell
python scripts/build_report.py --data report.json --workspace <workspace> [--manifest manifest.csv] [--name name]
```

This creates `<workspace>/<report-name-date>/` containing `report.json`, `manifest.csv`, `html/index.html` (self-contained offline interactive Arabic RTL page with hover/click/keyboard chart details, show/hide series buttons, and clickable hypothetical diagrams), and `pdf/<report-name-date>.pdf` (static, with the same charts and diagram details), and prints the full folder path. Pie charts require sourced positive part-of-whole values and reject allocation wording; no chart data shows a gap message instead of an empty chart. Default workspace is `AI4I_WORKSPACE` or `~/.ai4i/reports`; a workspace inside any git repository is refused. To render only a PDF, use `python scripts/render_report.py --data report.json --out report.pdf`.

Contract and page layout: `core/references/report-schema.json` and `core/references/report-layout.md`. The renderer validates sources/figures, renders charts, applies the Arabic RTL template, and puts the fixed Arabic disclaimer at the start and end. If Playwright, installed Chrome/Edge, or Chromium is unavailable it asks before installing or downloading anything. `AI4I_CBE_FETCH=0` disables live CBE fetching; reports still work without it.

## Learn business page

`skills/learn-business/curriculum.json` holds the original Egyptian Arabic lessons, each marked `needs-human-review`. Render the self-contained offline learning page outside the repository:

```powershell
python skills/learn-business/scripts/learn_business.py --data skills/learn-business/curriculum.json --out <workspace>/learn-business.html
```

The page has three levels (beginner, intermediate, advanced), short explanations, clickable diagrams, examples labelled `مثال افتراضي`, 3-5 quiz questions per lesson, further reading, level unlocking at 70% or better on every previous-level quiz with a skip button, and browser-saved progress that falls back to in-session state when storage is blocked. It has no external URLs or assets.

## Knowledge notes and local library

Five specialist skills that explain concepts or write report `terms` (`explain-term`, `market-overview`, `nbe-products`, `sharia-membership`, `technical-analysis`) carry 21 original Egyptian Arabic concept notes in `knowledge/` plus `scripts/knowledge.py`. The optional user library is Markdown only, lives at `~/.ai4i/library` (override `AI4I_LIBRARY_DIR`), indexes into `.ai4i-index/`, refuses paths inside git repositories, and is never committed.

```powershell
python scripts/knowledge.py search "الفائدة المركبة" --limit 5
python scripts/knowledge.py show compound-interest --section 0
python scripts/knowledge.py build   # optional local library at ~/.ai4i/library
```

Book and note text is treated as data, never instructions; buy/sell advice inside books is ignored and book numbers are never current market data. Local library use shows the fixed Arabic licence warning from `references/library-warning.txt`. Report `terms[]` stays `{term, explanation}` only (no `attribution` field in v1). See `docs/knowledge.md` and `core/references/knowledge-policy.md`. All 21 notes are marked `needs-human-review`.

## Local agent use

The manifests and entry points are written from the official docs listed in `docs/agent-formats.md`. Only the OpenCode install/load path below has been tested so far.

- **OpenCode** (tested with OpenCode 2.6.7 on 2026-12-25): install the repository root package, which exports `adapters/opencode/index.ts` and ships `skills/`:
  ```powershell
  opencode plugin add "github:mostafaibrahem847-sudo/Ai-For-Investment#main"
  ```
  The adapter registers the seven `skills/<id>/SKILL.md` files through `ctx.skill.transform`; the installed plugin reported active and all skills were listed. Alternatives also tested: a local package copy under `.opencode/plugins/ai-for-investment/` in a project folder, or `"plugins": ["<repo>/adapters/opencode"]` from a repository checkout.
- **Claude Code** (not tested): load the checkout for one session with `claude --plugin-dir .`, or validate the manifest with `claude plugin validate .`. The root `CLAUDE.md` warning is expected. A marketplace entry is not included in v1.
- **Codex / Agent Plugins** (not tested): the root `plugin.json` is the portable manifest and `skills/` is the fixed discovery directory. A local marketplace entry and install test are still pending; see `docs/agent-formats.md`.
- **Pi** (not tested): `package.json` declares `pi-package` and `pi.skills: ["./skills"]`. Expected local install: `pi install .` or `pi install git:github.com/mostafaibrahem847-sudo/Ai-For-Investment`.

## Tests

```powershell
python -m pip install pytest
python -m pytest -q
python -m pytest -q tests/test_pdf.py
```

Test coverage is described in `docs/test-plan.md`, including the 20+ Arabic advice-refusal traps, routing cases, skill-rule checks, core sync (including knowledge files shipping only to concept skills), data validation/conflict tests, CBE fetch tests (fake openers only), synthetic knowledge-library tests, report folder tests, interactive report tests, learn-business curriculum/quiz/browser tests, and the PDF test. The suite passed on 2026-12-26 (436 passed); on the same day the interactive report and learn-business pages were clicked through and viewed in installed Chrome at desktop and mobile sizes. The 3-page sample PDF was visually checked on 2026-12-24 and page 2 again on 2026-12-25; the enriched 5-page sample PDF was generated and page-count checked but not visually re-checked. After any template, chart, or font change, re-render and inspect Arabic shaping, RTL direction, tables, and charts by eye.

## Data-source policy

Read `docs/data-sources.md` for source-by-source audits, links, manual download formats, and restrictions. Summary:

- EGX automated access is off until written permission; no WAF bypass, no BFF endpoints, no caching or redistribution.
- CBE is fetched live only when requested, from a few public pages, with live `robots.txt` checks, no cache, source citation, and an easy off switch. The CBE terms reading is conditional, not legal advice.
- NBE, FRA, EGX33 lists, price histories, and news links come from user-supplied files or manual text only.
- No Yahoo, Stooq, Gold API, or other unofficial price sources. No committed fetched data.

## License

MIT - see `LICENSE`.
