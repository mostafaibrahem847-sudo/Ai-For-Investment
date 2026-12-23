# AI For Investment

> **Status:** written, not tested (2026-12-23). No tests, agent installations, package installs, PDF renders, or live data fetches have been run for this revision.

Open-source Agent Skills that help people explore and understand the Egyptian market through sourced, plain Egyptian Arabic reports. **Analysis and education only - never investment advice.**

- Works as a plugin package for **OpenCode**, **Claude Code**, **Codex**, and **Pi** from one shared set of six skills.
- Free and open source (MIT). Repository docs are English only; reports and replies to end users are simple Egyptian Arabic.
- Every number needs a source, link, and date. Calculations are done by scripts, never by the model's mental math.
- Missing, old, or conflicting data is shown clearly instead of being guessed or hidden.

## What is in v1

| Skill | What it does |
| --- | --- |
| `ai-for-investment` | Router. Refuses buy/sell/allocate questions with the exact Arabic refusal, then routes to the right specialist skill. |
| `market-overview` | Egyptian market or sector overview, neutral comparison of stocks/gold/silver/certificates/funds, official headlines as links, optional CBE fetch. Produces a PDF. |
| `nbe-products` | Explains NBE certificates and NBE fund prices from user-supplied files. **NBE only - not the whole market.** Produces a PDF. |
| `sharia-membership` | Checks whether a stock is in the official EGX33 Shariah index using a user-supplied official list only. Not a fatwa; no private screening calculation. |
| `technical-analysis` | Descriptive-only review of a user-supplied price history file with scripted indicators. No signals, no live prices. Produces a PDF. |
| `explain-term` | Short plain-Egyptian-Arabic explanation of one financial term with a clearly labelled hypothetical example. |

Out of scope for v1: single-company deep reports, company-vs-company comparisons, Saudi/UAE markets, live single-stock prices, EGX automated access, listed EGX funds such as KASAB, non-NBE banks/funds, and manual news summaries.

## Repository layout

```text
AGENTS.md / CLAUDE.md      contributor and agent instructions
plugin.json                Agent Plugins / Codex portable manifest
.claude-plugin/plugin.json Claude Code manifest
package.json               Pi package manifest
core/                      single source: references, scripts, report assets
scripts/sync_core.py       copies core/ into every skill; --check verifies
skills/                    six self-contained skills with generated copies
adapters/opencode/         thin OpenCode skill registration adapter
tests/                     automated tests and synthetic fixtures
docs/                      architecture, skills, agent formats, sources, test plan
```

`docs/architecture.md` explains the shared-core design and why generated copies are committed. Never edit generated copies inside `skills/<id>/scripts`, `skills/<id>/references`, or `skills/<id>/assets`; edit `core/` and run:

```powershell
python scripts/sync_core.py
python scripts/sync_core.py --check
```

## Dependencies and pending downloads

Core data scripts use only the Python standard library (Python 3.10+; developed against Python 3.14). PDF rendering needs extra downloads that were **not** performed during the untested Phase 4-6 pass:

```powershell
python -m pytest --version   # install if missing: python -m pip install pytest
python -m pip install -r core/scripts/requirements.txt
python -m playwright install chromium
```

`core/scripts/requirements.txt` lists `playwright` (HTML-to-PDF through Chromium) and `pypdf` (PDF test inspection).

Fonts are pending manual download and are **not included** in the repository:

- `core/assets/fonts/NotoNaskhArabic-Regular.ttf`
- `core/assets/fonts/NotoNaskhArabic-Bold.ttf`
- `core/assets/fonts/OFL.txt`

Download Noto Naskh Arabic under the SIL Open Font License 1.1 from the official Noto fonts distribution, place the two `.ttf` files and `OFL.txt` in `core/assets/fonts/`, then run `python scripts/sync_core.py`. Until then the CSS falls back to installed Arabic-capable fonts (`Segoe UI`, `Tahoma`, `sans-serif`). This has not been visually verified.

## Generate a report PDF

Skills build a validated `report.json` in a session workspace outside this repository, then run:

```powershell
python scripts/render_report.py --data report.json --out report.pdf
```

Contract and page layout: `core/references/report-schema.json` and `core/references/report-layout.md`. The renderer validates sources/figures, renders charts, applies the Arabic RTL template, and puts the fixed Arabic disclaimer at the start and end. `AI4I_CBE_FETCH=0` disables live CBE fetching; reports still work without it.

## Local agent use (expected paths, not yet tested)

These manifests and entry points were written from the official docs listed in `docs/agent-formats.md`; **none of the installs below have been verified**.

- **OpenCode:** add the adapter directory to `opencode.json(c)`:
  ```json
  {
    "plugins": ["./adapters/opencode"]
  }
  ```
  The adapter registers the six `skills/<id>/SKILL.md` files through `ctx.skill.transform`. It resolves `skills/` two levels above `adapters/opencode`, so it currently assumes a repository checkout. Whether OpenCode loads bundled skill files after installation is an open test item.
- **Claude Code:** load the checkout for one session with `claude --plugin-dir .`, or validate the manifest with `claude plugin validate .`. The root `CLAUDE.md` warning is expected. A marketplace entry is not included in v1.
- **Codex / Agent Plugins:** the root `plugin.json` is the portable manifest and `skills/` is the fixed discovery directory. A local marketplace entry and install test are still pending; see `docs/agent-formats.md`.
- **Pi:** `package.json` declares `pi-package` and `pi.skills: ["./skills"]`. Expected local install: `pi install .` or `pi install git:github.com/mostafaibrahem847-sudo/Ai-For-Investment` (not tested).

## Tests

```powershell
python -m pip install pytest
python -m pytest -q
python -m pytest -q tests/test_pdf.py
```

Test coverage is described in `docs/test-plan.md`, including the 20+ Arabic advice-refusal traps, routing cases, skill-rule checks, core sync, data validation/conflict tests, CBE fetch tests, and the PDF test. After any template or font change, open the generated PDF (or rendered page images) and check Arabic shaping, RTL direction, tables, and charts visually; this manual check has not been done yet.

## Data-source policy

Read `docs/data-sources.md` for source-by-source audits, links, manual download formats, and restrictions. Summary:

- EGX automated access is off until written permission; no WAF bypass, no BFF endpoints, no caching or redistribution.
- CBE is fetched live only when requested, from a few public pages, with live `robots.txt` checks, no cache, source citation, and an easy off switch. The CBE terms reading is conditional, not legal advice.
- NBE, FRA, EGX33 lists, price histories, and news links come from user-supplied files or manual text only.
- No Yahoo, Stooq, Gold API, or other unofficial price sources. No committed fetched data.

## License

MIT - see `LICENSE`.
