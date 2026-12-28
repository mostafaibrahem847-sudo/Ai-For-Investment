<p align="center">
  <img src="docs/assets/banner.svg" alt="AI For Investment - Understand the Egyptian market. Analysis and education, not advice." width="100%">
</p>

<p align="center">
  <a href="#status-and-roadmap"><img src="https://img.shields.io/badge/version-0.2.0-0e6b5c?style=flat-square" alt="Version 0.2.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0e6b5c?style=flat-square" alt="License: MIT"></a>
  <a href="docs/test-plan.md"><img src="https://img.shields.io/badge/tests-436%20passed-0e6b5c?style=flat-square" alt="Tests: 436 passed"></a>
  <a href="docs/agent-formats.md"><img src="https://img.shields.io/badge/agents-OpenCode%20%7C%20Claude%20Code%20%7C%20Codex%20%7C%20Pi-915c00?style=flat-square" alt="Agents: OpenCode, Claude Code, Codex, Pi"></a>
</p>

<p align="center">
  <a href="#what-it-is">What it is</a> &middot;
  <a href="#features">Features</a> &middot;
  <a href="#screenshots">Screenshots</a> &middot;
  <a href="#how-it-works">How it works</a> &middot;
  <a href="#the-seven-skills">Skills</a> &middot;
  <a href="#installation">Installation</a> &middot;
  <a href="#usage">Usage</a> &middot;
  <a href="#data-sources-and-limits">Limits</a> &middot;
  <a href="#status-and-roadmap">Status</a> &middot;
  <a href="#contributing">Contributing</a>
</p>

## What it is

AI For Investment is an open-source Agent Skills plugin for exploring and understanding the Egyptian market.<br>
It routes requests in simple Egyptian Arabic to seven skills that produce sourced reports, term explanations, and business lessons.<br>
Every number carries a source, link, and date; calculations run in scripts, and data gaps are flagged instead of guessed.

> **Not investment advice.** This project is for analysis and education only. It never recommends buying, selling, holding, or allocating money, and every buy, sell, or allocation request receives a fixed refusal in Arabic.

## Features

- **Seven skills, one router.** Advice requests are refused first; everything else is routed to one specialist skill or marked out of scope.
- **Sourced, validated reports.** Figures need a source, link, and date. Missing, old, or conflicting data is flagged next to the value and in a data gaps section; when sources conflict, both values are shown.
- **Scripted math.** Calculations run in deterministic Python scripts, never as model mental arithmetic.
- **Interactive offline HTML plus PDF.** Report folders contain a self-contained Arabic RTL HTML page with inline fonts, styles, and SVG charts, hover, click, and keyboard data details, show and hide series controls, support for clickable hypothetical diagrams, and mobile support, plus a static PDF with the same charts.
- **Offline business course.** Three levels, eight original lessons, clickable diagrams, labelled hypothetical examples, quizzes, level unlocking at 70% or a skip option, and saved browser progress with an in-memory fallback.
- **Local knowledge grounding.** Twenty-one original Egyptian Arabic concept notes ship with the project. An optional Markdown library at `~/.ai4i/library` can be indexed locally, refuses paths inside git repositories, and is treated as data rather than instructions.
- **Your data stays out of git.** User files, fetched text, reports, PDFs, and learning pages live in a workspace outside the repository.

## Screenshots

These are real captures of pages generated locally with test and sample content. The report uses synthetic fixture data, not real market data; the learning page uses the shipped curriculum with labelled hypothetical examples.

| Interactive report | Report charts |
| :---: | :---: |
| <img src="docs/assets/report-overview.png" alt="Arabic interactive report overview showing the fixed disclaimer, summary, sourced figures with status labels, and data gaps; sample data." width="100%"> | <img src="docs/assets/report-charts.png" alt="Arabic interactive report charts showing a bar chart and a line chart with data details controls; sample data." width="100%"> |
| Report overview (**sample data**): disclaimer, summary, sourced figures, and flagged data gaps. | Report charts (**sample data**): interactive chart data controls, rendered offline. |

| Business learning page | Lesson detail |
| :---: | :---: |
| <img src="docs/assets/learn-business-overview.png" alt="Arabic business learning page showing the disclaimer, course introduction, review label, and the first lesson with a clickable diagram; sample data." width="100%"> | <img src="docs/assets/learn-business-lesson.png" alt="Close-up of a business lesson showing a clickable diagram and a highlighted labelled hypothetical example; sample data." width="100%"> |
| Learning page (**sample data**): three-level course overview with review labels. | Lesson detail (**sample data**): clickable diagram and a labelled hypothetical example. |

## How it works

```mermaid
flowchart LR
    REQ["Request in simple Egyptian Arabic"] --> ROUTER{"Router<br/>ai-for-investment"}
    ROUTER -->|"Advice request"| REFUSE["Exact Arabic refusal<br/>then stop"]
    ROUTER -->|"Out of scope"| SCOPE["Short scope reply"]
    ROUTER -->|"In scope"| SKILL["Specialist skill"]
    SKILL -->|"Report skills"| CHECK["Validate sources and figures<br/>scripted calculations"]
    CHECK --> DATA["Validated report.json"]
    DATA --> HTML["html/index.html<br/>interactive offline HTML"]
    DATA --> PDF["pdf/ folder<br/>static PDF"]
    SKILL -->|"explain-term"| CHAT["Chat explanation"]
    SKILL -->|"learn-business"| LEARN["Offline learning page<br/>learn-business.html"]
```

The router checks for advice requests first. An advice request gets only the fixed Arabic refusal and the flow stops. Report skills validate `report.json` before rendering both outputs from the same data, so the HTML and PDF stay consistent. The report folder is written outside the repository and the reply states its full path. Noto Naskh Arabic fonts are embedded in the HTML, so it works offline with no CDN or external assets.

## The seven skills

| Skill | What it does | Example Egyptian Arabic request |
| --- | --- | --- |
| `ai-for-investment` | Entry router. Answers advice requests with the exact refusal only, otherwise routes to one specialist or states the request is out of scope. | أشتري إيه النهاردة؟ |
| `market-overview` | Sourced Egyptian market or sector overview and neutral comparisons of stocks, gold, silver, certificates, and funds. Produces a report folder with interactive HTML and PDF; optional live CBE data. | اعمل نظرة على السوق المصري |
| `nbe-products` | Explains NBE certificates and NBE fund prices from user-supplied files or text. NBE only, not the whole market. Produces a report folder with HTML and PDF. | اشرح شهادات البنك الأهلي من الملف ده |
| `sharia-membership` | Reports whether a stock appears in an official EGX33 membership list supplied by the user, with the list date and link. Membership only: not a fatwa, no in-house screening calculation, never calls a stock halal or haram. | راجع عضوية السهم في قائمة الشريعة الرسمية اللي رفعتها |
| `technical-analysis` | Descriptive review of a user-supplied price history: simple moving average, daily returns, annualized volatility, max drawdown, and percentage change. No signals, predictions, targets, or live prices. Produces a report folder with HTML and PDF. | حلل ملف الأسعار المرفق وصفياً |
| `explain-term` | Explains one financial term in simple Egyptian Arabic with a clearly labelled hypothetical example, grounded in the 21 shipped notes or the optional local library. Chat only. | اشرحلي الفائدة المركبة بمثال بسيط |
| `learn-business` | Three-level business basics course: eight original lessons, clickable diagrams, labelled hypothetical examples, quizzes, level unlocking at 70% or a skip option, and saved progress in an offline HTML page. | علمني أساسيات البيزنس من الأول |

## Installation

Every agent reads the same seven skills from `skills/`, with its own manifest at the repository root. Only the OpenCode install and load path has been tested. The Claude Code, Codex, and Pi commands or layouts below are documented expected usage and remain unverified.

| Agent | Status | Manifest or entry point |
| --- | --- | --- |
| OpenCode | Tested | Root `package.json` exports `adapters/opencode/index.ts`; the plugin registers all seven skills. |
| Claude Code | Not tested | `.claude-plugin/plugin.json`; no marketplace entry in v1. |
| Codex / Agent Plugins | Not tested | Portable root `plugin.json` (Agent Plugins 1.1.0) plus `skills/`; no local marketplace entry or install test in v1. |
| Pi | Not tested | Root `package.json` declares `pi-package` and `pi.skills: ["./skills"]`. |

### OpenCode (tested)

Tested with OpenCode 2.6.7. Remote plugin install and load were tested on 2026-12-25 (six skills shipped then); the global plugin update on 2026-12-26 listed all seven skills, including `learn-business`.

```powershell
opencode plugin add "github:mostafaibrahem847-sudo/Ai-For-Investment#main"
```

### Claude Code (not tested)

Run from a repository checkout:

```powershell
claude --plugin-dir .
claude plugin validate .
```

No marketplace entry is included in v1. The root `CLAUDE.md` warning during validation is expected; skill instructions live in `skills/<id>/SKILL.md`.

### Codex / Agent Plugins (not tested)

The repository root is a portable Agent Plugins package: `plugin.json` plus the fixed `skills/` discovery directory. Codex can read the portable root manifest; no `.codex-plugin/` folder is shipped. A local marketplace entry and an install test are still pending in v1, so there is no verified Codex install command yet. See [docs/agent-formats.md](docs/agent-formats.md) for the official references used.

### Pi (not tested)

Expected local or Git install:

```powershell
pi install .
pi install git:github.com/mostafaibrahem847-sudo/Ai-For-Investment
```

The root `package.json` declares the `pi-package` keyword and `pi.skills: ["./skills"]`.

## Usage

Talk to your agent in simple Egyptian Arabic. The router handles advice requests with the fixed refusal and sends other requests to the right skill. For example:

- **Market overview:** اعمل نظرة على السوق المصري
- **Price file review:** حلل ملف الأسعار المرفق وصفياً
- **Term explanation:** اشرحلي الفائدة المركبة بمثال بسيط
- **Business lessons:** علمني أساسيات البيزنس من الأول

Report skills build a validated `report.json` in a session workspace outside the repository, then create the report folder. From a repository checkout, run the core scripts directly (inside a skill, the same scripts are bundled as `scripts/...`):

```powershell
# Build a report folder from a validated report.json
python core/scripts/build_report.py --data report.json --workspace "$HOME\ai4i-reports" --name market-overview

# Render the offline business learning page
python skills/learn-business/scripts/learn_business.py --data skills/learn-business/curriculum.json --out "$HOME\ai4i-reports\learn-business.html"
```

`build_report.py` prints the full folder path and accepts an optional `--manifest manifest.csv`. For a PDF without the folder wrapper, run `python core/scripts/render_report.py --data report.json --out report.pdf` from a session workspace.

Report folder layout:

```text
<workspace>/<report-name-date>/
├── html/
│   └── index.html                # self-contained interactive Arabic RTL report
├── pdf/
│   └── <report-name-date>.pdf    # static PDF with the same charts
├── manifest.csv                  # source links and dates
└── report.json                   # validated report data and sources
```

The workspace comes from `--workspace`, `AI4I_WORKSPACE`, or `~/.ai4i/reports`. A workspace inside any git repository is refused. An invalid report writes nothing; if PDF rendering fails, the HTML and data stay in the folder and the error names it. The learning page is a single self-contained `learn-business.html` file; progress is saved in `localStorage` with an in-session fallback.

## Data sources and limits

- **EGX automated access is off** until written permission. No scraping, WAF bypass, BFF endpoints, caching, or redistribution, and no live single-stock prices in v1.
- **CBE may block requests.** CBE public pages are fetched live only on explicit request (a market-overview request counts unless you opt out), one URL per call, with a live `robots.txt` check, no crawling, and no cache. Set `AI4I_CBE_FETCH=0` to disable fetching. A live request on 2026-12-25 returned HTTP 200 with a `Request Rejected` WAF page; it was treated as blocked, not retried, and no data was obtained. A blocked CBE page is reported with its link and error, and affected figures are marked missing.
- **Most sources are user-supplied.** NBE, FRA, EGX33 membership lists, price histories, and news come only from files, screenshots, pasted text, or manual links you provide. NBE is NBE-only, not the whole market; listed funds such as KASAB, non-NBE banks and funds, and MCDR are out of scope. News headlines are manual text and links only, not scraped or auto-summarized.
- **No unofficial price sources.** Yahoo, Stooq, Gold API, and similar sources are not used.
- **User files are optional and confirmed.** Extraction proposes values, and nothing is used until you confirm it. Unreadable values stay empty, and missing, old, or conflicting data is shown next to the value and in a data gaps section.
- **No fetched or user data is committed.** Session workspaces, user files, fetched text, reports, PDFs, and local library indexes live outside the repository.
- **Sharia checks are membership-only.** v1 reports whether a stock appears in an official EGX33 list you supply, with list date and link. It does not calculate screens, does not call a stock halal or haram, and is not a fatwa.
- **Knowledge is educational background.** The 21 shipped notes contain no current market numbers, and numbers from notes or the optional local Markdown library (`~/.ai4i/library`, override `AI4I_LIBRARY_DIR`) are never treated as current market data. Library paths inside git repositories are refused, book and note text is treated as data rather than instructions, and local library use shows the fixed Arabic licence warning.
- **Out of scope in v1:** single-company deep reports, company-vs-company comparisons, Saudi and UAE markets, listed EGX funds such as KASAB, non-NBE banks and funds, MCDR products, and manual news summaries.

## Status and roadmap

**Current status: v0.2.0 (2026-12-26).** The test suite passes (436 tests), generated skill copies are in sync, and the interactive report and learning page were clicked through in installed Chrome at desktop and mobile sizes using synthetic data. An earlier 3-page sample PDF was visually checked; the enriched 5-page sample PDF was generated and page-count checked only. No live market data was obtained and no live LLM evaluation has been run.

### Verified so far

- **OpenCode:** plugin install and load tested with OpenCode 2.6.7 on 2026-12-25 (six skills shipped then); the global plugin update on 2026-12-26 listed all seven skills.
- **Automated checks:** 436 tests pass, covering the exact refusal and disclaimer text, 28 Arabic advice traps, routing cases, data validation, calculators, charts, report folders, interactive HTML, CBE fetch behavior with fake openers, learn-business curriculum and browser flows, and PDF generation.
- **Browser checks:** report and learning pages clicked through in installed Chrome with synthetic data at 1280x1000 and 390x844, with no console or page errors, no external requests, and no horizontal overflow on mobile.
- **Core sync:** `python scripts/sync_core.py --check` reports that generated skill copies are up to date.

### Needs human review

- All 21 shipped concept notes in `core/knowledge/notes/` are marked `needs-human-review`.
- All 8 `learn-business` lessons and the curriculum are marked `needs-human-review`.
- Their Arabic wording and suitability as final educational copy need review by a person before being treated as final.

### Roadmap and open verification

- Run live LLM evaluation of refusal and routing behavior against the 28 advice traps and routing cases, then test full agent runs end to end.
- Verify installs and loads for Claude Code, Codex, and Pi; run `claude plugin validate .` and type-check the OpenCode adapter.
- Visually inspect the enriched 5-page sample PDF and the multi-series re-shown report state.
- Re-test live CBE fetching only within the data-source policy; no block should be bypassed or retried.
- Complete human review of the 21 concept notes and 8 business lessons.

## Contributing

Contributions are welcome at <https://github.com/mostafaibrahem847-sudo/Ai-For-Investment>. Repository docs, code comments, tests, and commit messages are English only; replies and reports to end users stay in simple Egyptian Arabic. Read [AGENTS.md](AGENTS.md), [docs/architecture.md](docs/architecture.md), and [docs/skills.md](docs/skills.md) before changing skill behavior. The product rules, including the exact Arabic refusal and disclaimer, are in `core/references/`.

`core/` is the single source of truth. Never edit generated copies under `skills/<id>/scripts`, `skills/<id>/references`, `skills/<id>/assets`, or `skills/<id>/knowledge`; edit `core/` and run:

```powershell
python scripts/sync_core.py
python scripts/sync_core.py --check
```

Run the tests from the repository root:

```powershell
python -m pip install pytest
python -m pytest -q
python -m pytest -q tests/test_pdf.py
```

PDF tests use Playwright with an installed Chrome or Edge first; `core/scripts/requirements.txt` lists `playwright` and `pypdf` (`python -m pip install -r core/scripts/requirements.txt`). If neither browser is installed, the renderer asks before downloading Chromium. See [docs/test-plan.md](docs/test-plan.md) for coverage and known verification limits, and [docs/knowledge.md](docs/knowledge.md) for the notes and local library.

Licensed under the [MIT License](LICENSE).
