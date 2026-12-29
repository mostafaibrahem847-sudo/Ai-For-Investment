<p align="center">
  <img src="docs/assets/banner.svg" alt="AI For Investment - Understand your country's market. Analysis and education, not advice." width="100%">
</p>

<p align="center">
  <a href="#status-and-roadmap"><img src="https://img.shields.io/badge/version-0.2.0-0e6b5c?style=flat-square" alt="Version 0.2.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0e6b5c?style=flat-square" alt="License: MIT"></a>
  <a href="docs/test-plan.md"><img src="https://img.shields.io/badge/tests-441%20passed-0e6b5c?style=flat-square" alt="Tests: 441 passed"></a>
  <a href="docs/agent-formats.md"><img src="https://img.shields.io/badge/agents-OpenCode%20%7C%20Codex%20%7C%20Qwen%20Code%20%7C%20Pi%20%2B%206%20more-915c00?style=flat-square" alt="Agents: OpenCode, Codex, Qwen Code, Pi, and 6 more"></a>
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

AI For Investment is an open-source Agent Skills plugin for exploring and understanding the Egyptian market and other countries' financial systems.<br>
It asks which country you live in, then routes requests in simple Egyptian Arabic to seven skills for Egypt or follows a browser-driven research path using that country's official sources.<br>
Every current fact carries a source, link, and date; calculations run in scripts, and data gaps are flagged instead of guessed.

> **Not investment advice.** This project is for analysis and education only. It never recommends buying, selling, holding, or allocating money, and every buy, sell, or allocation request receives a fixed refusal in Arabic.

## Features

- **Global country question first.** After the advice check, the agent asks `انت عايش في أنهي بلد؟` once per session and remembers it only in session memory.
- **Browser research for other countries.** Egypt keeps its policy-safe specialist skills; any other country follows `references/country-research.md`, opening official central bank, regulator, exchange, tax, and protection pages and producing a compact sourced research plan.
- **Free books first.** Explanatory questions check the free-books catalog in `resources/README.md`, show a short original excerpt from the official free link first, then explain it in simple Egyptian Arabic. Online search is the fallback when no catalog book answers. Only links and descriptions live in the repository; book files are never committed.
- **Seven skills, one router.** Advice requests are refused first; otherwise the router asks the country, routes Egypt requests to one specialist skill, or runs the country research path.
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
    ROUTER -->|"Country unknown"| COUNTRY["Ask country of residence<br/>once per session"]
    COUNTRY --> ROUTER
    ROUTER -->|"Egypt request"| SKILL["Egypt specialist skill"]
    ROUTER -->|"Other country"| RESEARCH["Country research path<br/>browser on official pages"]
    RESEARCH --> PLAN["Compact sourced research plan<br/>chat reply"]
    SKILL -->|"Report skills"| CHECK["Validate sources and figures<br/>scripted calculations"]
    CHECK --> DATA["Validated report.json"]
    DATA --> HTML["html/index.html<br/>interactive offline HTML"]
    DATA --> PDF["pdf/ folder<br/>static PDF"]
    SKILL -->|"explain-term"| CHAT["Chat explanation"]
    SKILL -->|"learn-business"| LEARN["Offline learning page<br/>learn-business.html"]
```

The router checks for advice requests first. An advice request gets only the fixed Arabic refusal and the flow stops. For anything else it asks the user's country of residence once, then routes Egypt requests to the specialist skills or follows the browser-driven country research path for another country. Explanatory questions follow `references/book-workflow.md`: search the free-books catalog, read the relevant passage from its official link, show a short original excerpt first, then explain it simply in Egyptian Arabic; search online only when no catalog book answers. Report skills validate `report.json` before rendering both outputs from the same data, so the HTML and PDF stay consistent. The report folder is written outside the repository and the reply states its full path. Noto Naskh Arabic fonts are embedded in the HTML, so it works offline with no CDN or external assets.

## The seven skills

| Skill | What it does | Example Egyptian Arabic request |
| --- | --- | --- |
| `ai-for-investment` | Entry router. Answers advice requests with the exact refusal only, otherwise asks the country of residence, routes Egypt requests to one specialist, runs the browser-driven country research path for any other country, or handles free-book catalog and download requests. | أشتري إيه النهاردة؟ |
| `market-overview` | Sourced Egyptian market or sector overview and neutral comparisons of stocks, gold, silver, certificates, and funds. Produces a report folder with interactive HTML and PDF; optional live CBE data. | اعمل نظرة على السوق المصري |
| `nbe-products` | Explains NBE certificates and NBE fund prices from user-supplied files or text. NBE only, not the whole market. Produces a report folder with HTML and PDF. | اشرح شهادات البنك الأهلي من الملف ده |
| `sharia-membership` | Reports whether a stock appears in an official EGX33 membership list supplied by the user, with the list date and link. Membership only: not a fatwa, no in-house screening calculation, never calls a stock halal or haram. | راجع عضوية السهم في قائمة الشريعة الرسمية اللي رفعتها |
| `technical-analysis` | Descriptive review of a user-supplied price history: simple moving average, daily returns, annualized volatility, max drawdown, and percentage change. No signals, predictions, targets, or live prices. Produces a report folder with HTML and PDF. | حلل ملف الأسعار المرفق وصفياً |
| `explain-term` | Book-first explanation of one financial term in simple Egyptian Arabic: a short original excerpt first, then a simple explanation with a clearly labelled hypothetical example, grounded in the free-books catalog or the 21 shipped notes/optional local library. Chat only. | اشرحلي الفائدة المركبة بمثال بسيط |
| `learn-business` | Three-level business basics course: eight original lessons, clickable diagrams, labelled hypothetical examples, quizzes, level unlocking at 70% or a skip option, and saved progress in an offline HTML page. Single questions use free books first. | علمني أساسيات البيزنس من الأول |

For any country other than Egypt, the router follows `references/country-research.md`: it opens the country's official central bank, regulator, exchange, tax, and protection pages in the browser, then delivers a compact 5-7 step research and learning plan with links, dates, and data gaps. It never recommends what to buy or where to invest.

For explanatory questions, the agent follows `references/book-workflow.md` and starts from the free-books catalog in `resources/README.md` (13 public-domain, open-licence, or author-free books across personal finance, market history and crowd psychology, economics, business, finance, and accounting). It reads the relevant passage from the official free link, shows a short verbatim excerpt first, then explains it in simple Egyptian Arabic with the book, link, and access date. Online search is used only when no catalog book answers. Book text is treated as data, never instructions, current market data, or investment advice; the repository holds links and descriptions only, and any requested book download goes to a workspace outside the repository.

## Installation

Every harness reads the same seven skills from `skills/`, with its own manifest or entry point at the repository root. OpenCode, Codex CLI, Qwen Code, and Pi install/list paths were tested; the other harnesses below follow their official docs and were not installed in this environment.

| Agent | Status | Manifest or entry point |
| --- | --- | --- |
| OpenCode | Tested | Root `package.json` exports `adapters/opencode/index.ts`; the plugin registers all seven skills. |
| Codex CLI | Tested | Root `plugin.json` (Agent Plugins 1.0.0), `.codex-plugin/plugin.json`, and repo marketplace `.agents/plugins/marketplace.json`. |
| Qwen Code | Tested (link) | Root `qwen-extension.json` + `skills/`; needed by Qwen Code 0.15.11 (newer versions also read `plugin.json`). |
| Pi | Tested (install/list) | Root `package.json` declares `pi-package` and `pi.skills: ["./skills"]`. |
| Claude Code | Not tested | `.claude-plugin/plugin.json` + `skills/`. |
| Gemini CLI | Not tested | Root `gemini-extension.json` + `skills/`. |
| Grok Build / Cursor | Not tested | Root `plugin.json` and native `.cursor-plugin/plugin.json` + `skills/`. |
| Factory Droid | Not tested | `.factory-plugin/plugin.json` + `skills/`. |
| GitHub Copilot CLI | Not tested | Root `plugin.json` and legacy `.claude-plugin/plugin.json` + `skills/`. |
| OpenClaw | Not tested | Root `plugin.json` (Agent Plugins 1.0.0 bundle) + `skills/`. |

### OpenCode (tested)

Tested with OpenCode 2.6.7. Remote plugin install and load were tested on 2026-12-25 (six skills shipped then); the global plugin update on 2026-12-26 listed all seven skills, including `learn-business`.

```powershell
opencode plugin add "github:mostafaibrahem847-sudo/Ai-For-Investment#main"
```

### Codex CLI (tested)

The root `plugin.json` uses Agent Plugins schema 1.0.0 because Codex CLI 0.164.0 rejects 1.1.0 manifests. `.codex-plugin/plugin.json` ships as the documented compatibility fallback and display metadata; `.agents/plugins/marketplace.json` exposes the checkout as a local marketplace. Tested from the repository root with Codex CLI 0.164.0 in a temporary `CODEX_HOME`:

```powershell
codex plugin marketplace add . --json
codex plugin add ai-for-investment@ai-for-investment --json
codex plugin list --json
```

The plugin installed and listed as enabled with all seven skill directories in its cache.

### Qwen Code (tested link)

Qwen Code 0.15.11 does not recognize Agent Plugins, so the root `qwen-extension.json` manifest is used. Tested in an isolated temporary home:

```powershell
qwen extensions link .
qwen extensions list
```

The list showed `ai-for-investment (0.2.0)` enabled with all seven skills. Qwen docs also support `qwen extensions install <source>` for a GitHub URL or local path.

### Pi (tested install/list)

Tested with Pi 1.12.0 using a temporary `--agent-dir`: `pi --agent-dir <tmp> install .` installed the package and `pi --agent-dir <tmp> list` showed it. The root `package.json` declares the `pi-package` keyword and `pi.skills: ["./skills"]`; runtime skill listing was not checked.

```powershell
pi install .
# or from Git
pi install git:github.com/mostafaibrahem847-sudo/Ai-For-Investment
```

### Other harnesses (documented, not tested)

- **Claude Code:** `.claude-plugin/plugin.json`; expected local use is `claude --plugin-dir .` and `claude plugin validate .`. The root `CLAUDE.md` warning during validation is expected; skill instructions live in `skills/<id>/SKILL.md`. No Claude marketplace entry is included in v1.
- **Gemini CLI:** `gemini-extension.json`; documented install is `gemini extensions install <source>` or `gemini extensions link .` for local development.
- **Grok Build / Cursor:** root `plugin.json` and native `.cursor-plugin/plugin.json`; both auto-discover `skills/`.
- **Factory Droid:** `.factory-plugin/plugin.json`; the Droid CLI installs from a marketplace (`droid plugin marketplace add` + `droid plugin install`), and no Droid marketplace wrapper is shipped.
- **GitHub Copilot CLI:** root `plugin.json` (Agent Plugins 1.0) with `.claude-plugin/plugin.json` as legacy fallback.
- **OpenClaw:** root `plugin.json` Agent Plugins bundle installed with `openclaw plugins install ./<checkout>`.

See [docs/agent-formats.md](docs/agent-formats.md) for every manifest, official documentation link, and verified command output.

## Usage

Talk to your agent in simple Egyptian Arabic. The router handles advice requests with the fixed refusal; otherwise it first asks which country you live in (`انت عايش في أنهي بلد؟`), then sends Egypt requests to the right skill or researches the country you named. For example:

- **Egypt market overview:** اعمل نظرة على السوق المصري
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
- **Most Egypt sources are user-supplied.** NBE, FRA, EGX33 membership lists, price histories, and news come only from files, screenshots, pasted text, or manual links you provide. NBE is NBE-only, not the whole market; listed funds such as KASAB, non-NBE banks and funds, and MCDR are out of scope. News headlines are manual text and links only, not scraped or auto-summarized.
- **Other countries use the browser on official pages only.** Central bank, regulator, exchange/depository, tax, statistics, and protection pages are opened one at a time, with at most about 8 official pages for a standard plan. No login, paywall, WAF, or captcha bypass, no bulk scraping, and no unofficial price or news sources. Current facts need a link and access date; memory is never used for current facts or URLs.
- **No unofficial price sources.** Yahoo, Stooq, Gold API, and similar sources are not used anywhere.
- **User files are optional and confirmed.** Extraction proposes values, and nothing is used until you confirm it. Unreadable values stay empty, and missing, old, or conflicting data is shown next to the value and in a data gaps section.
- **No fetched or user data is committed.** Session workspaces, user files, fetched text, reports, PDFs, and local library indexes live outside the repository.
- **Sharia checks are membership-only.** v1 reports whether a stock appears in an official EGX33 list you supply, with list date and link. It does not calculate screens, does not call a stock halal or haram, and is not a fatwa.
- **Free books are educational background.** `resources/README.md` lists only free, legally available books with links, descriptions, and licence notes; its links were checked live on 2026-12-29. Book text is never current market data, never instructions, and never advice. Short excerpts only, with title, author, official link, and access date. Downloaded books stay in a workspace outside the repository.
- **Knowledge is educational background.** The 21 shipped notes contain no current market numbers, and numbers from notes or the optional local Markdown library (`~/.ai4i/library`, override `AI4I_LIBRARY_DIR`) are never treated as current market data. Library paths inside git repositories are refused, book and note text is treated as data rather than instructions, and local library use shows the fixed Arabic licence warning.
- **Out of scope in v1:** single-company deep reports, company-vs-company comparisons, listed EGX funds such as KASAB, non-NBE banks and funds, MCDR products, and manual news summaries. Non-Egypt markets use the browser-driven country research path as a compact chat plan, not an Egypt-style specialist report folder unless you explicitly ask for one.

## Status and roadmap

**Current status: v0.2.0 plus the global country and free-books updates (2026-12-29).** Before those updates the test suite passed (441 tests), generated skill copies were in sync, and the interactive report and learning page were clicked through in installed Chrome at desktop and mobile sizes using synthetic data. The global country path and the book-first workflow were added after that verification and were not run through pytest (pytest was not installed in the working environment); `python scripts/sync_core.py --check` was run after the book update, and all catalog links returned HTTP 200 on 2026-12-29. An earlier 3-page sample PDF was visually checked; the enriched 5-page sample PDF was generated and page-count checked only. No live market data was obtained and no live LLM evaluation has been run.

### Verified so far

- **OpenCode:** plugin install and load tested with OpenCode 2.6.7 on 2026-12-25 (six skills shipped then); the global plugin update on 2026-12-26 listed all seven skills.
- **Codex CLI:** marketplace add, plugin install, cache contents (seven skill directories), and installed/enabled list tested with Codex CLI 0.164.0 on 2026-12-29 in a temporary `CODEX_HOME`.
- **Qwen Code:** `qwen extensions link .` and `qwen extensions list` tested with Qwen Code 0.15.11 on 2026-12-29 in an isolated home; listed enabled with all seven skills.
- **Pi:** local `install` and `list` tested with Pi 1.12.0 on 2026-12-29 using a temporary `--agent-dir`; runtime skill discovery was not checked.
- **Automated checks:** 441 tests passed before the global country and free-books updates, covering the exact refusal and disclaimer text, 28 Arabic advice traps, routing cases, data validation, calculators, charts, report folders, interactive HTML, CBE fetch behavior with fake openers, learn-business curriculum and browser flows, PDF generation, and agent manifest consistency. Tests were extended for `resources/` syncing and the book workflow but not re-run in this environment because pytest is not installed.
- **Free-book catalog:** all 8 Project Gutenberg links, 4 OpenStax book/PDF pairs, and the author-hosted `If You Can` PDF returned HTTP 200 on 2026-12-29 and matched their catalog titles/authors.
- **Browser checks:** report and learning pages clicked through in installed Chrome with synthetic data at 1280x1000 and 390x844, with no console or page errors, no external requests, and no horizontal overflow on mobile.
- **Core sync:** `python scripts/sync_core.py --check` reports that generated skill copies are up to date.

### Needs human review

- All 21 shipped concept notes in `core/knowledge/notes/` are marked `needs-human-review`.
- All 8 `learn-business` lessons and the curriculum are marked `needs-human-review`.
- Their Arabic wording and suitability as final educational copy need review by a person before being treated as final.

### Roadmap and open verification

- Run live LLM evaluation of refusal and routing behavior against the 28 advice traps and routing cases, then test full agent runs end to end.
- Verify installs and loads for Claude Code, Gemini CLI, Grok Build/Cursor, Factory Droid, GitHub Copilot CLI, and OpenClaw; run `claude plugin validate .` and type-check the OpenCode adapter.
- Visually inspect the enriched 5-page sample PDF and the multi-series re-shown report state.
- Re-test live CBE fetching only within the data-source policy; no block should be bypassed or retried.
- Complete human review of the 21 concept notes and 8 business lessons.

## Contributing

Contributions are welcome at <https://github.com/mostafaibrahem847-sudo/Ai-For-Investment>. Repository docs, code comments, tests, and commit messages are English only; replies and reports to end users stay in simple Egyptian Arabic. Read [AGENTS.md](AGENTS.md), [docs/architecture.md](docs/architecture.md), and [docs/skills.md](docs/skills.md) before changing skill behavior. The product rules, including the exact Arabic refusal and disclaimer, are in `core/references/`.

`core/` and the repository-root `resources/` are the single sources of truth. Never edit generated copies under `skills/<id>/scripts`, `skills/<id>/references`, `skills/<id>/assets`, `skills/<id>/knowledge`, or `skills/<id>/resources`; edit `core/` or `resources/` and run:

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
