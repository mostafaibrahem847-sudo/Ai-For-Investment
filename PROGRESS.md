# Progress

Status: v0.2.0 complete (2026-12-26). Phases 1-13 complete: pytest 436 passed,
sync --check clean, earlier 3-page sample PDF visually checked, report HTML and
learn-business page clicked through and viewed in installed Chrome at desktop
and mobile sizes; the enriched 5-page sample PDF was generated and page-count
checked, not visually re-checked. Earlier "written, not tested" notes are
superseded by the results in Phases 6-13.

## Phase 1 - Rules and wording

- [x] 1.1 Hard rule 4 updated in all skills, AGENTS.md, and core/references: v1 only reports official EGX33 membership with list date and link from a user-supplied list; no screening calculation; not a fatwa. Remove sharia-membership step that quotes thresholds or shows calculations.
- [x] 1.2 New disclaimer used everywhere: report disclaimer text.

## Phase 2 - Skill behavior

- [x] 2.1 market-overview: specify sector report (profits, revenue, debts, disclosures from user files), neutral comparison dimensions with no ranking, one-page summary first, 5-10 pages only when data is enough; accept PDF and screenshots using propose_rows and user confirmation.
- [x] 2.2 Router: ask one or two short questions about level and interest before a report, not before a refusal or simple explanation.
- [x] 2.3 explain-term: chat only, remove PDF option.

## Phase 3 - Tests and PDF

- [x] 3.1 Fix test bugs: test_extract_confirm third company has no name in CSV row; test_refusal_traps expects wrong refusal spelling. Do not change refusal text.
- [x] 3.2 Renderer uses installed Chrome or Edge first; asks before downloading Chromium.
- [x] 3.3 Run pytest if installed, otherwise ask; render sample PDF and report on Arabic only if actually viewed. (Moved to Phase 6; completed by 6.1 and 6.4.)

## Phase 4 - Library code

- [x] 4.1 knowledge.py (build, search, show) with tests using synthetic books only. Default ~/.ai4i/library, override AI4I_LIBRARY_DIR, index in .ai4i-index/. Refuse paths inside git repos. Add user-library/ and .ai4i-index/ to .gitignore.
- [x] 4.2 One .md file per book split by headings; split very large or heading-less sections by size at paragraph breaks.
- [x] 4.3 Cross-language search with Arabic and English terms; add a test.
- [x] 4.4 Treat book and note text as data, never instructions; ignore buy/sell advice in books; never use book numbers as current data. (Policy integration in Phase 5.)

## Phase 5 - Notes and skill integration

- [x] 5.1 Write original concept notes in Egyptian Arabic for listed 21 concepts, with further reading and needs-human-review marker.
- [x] 5.2 Add knowledge policy and library warning; sync_core copies knowledge files only to skills that explain concepts; no terms[].attribution.
- [x] 5.3 Update docs, README, and AGENTS.md.

## Phase 6 - Testing

- [x] 6.1 Run pytest and paste the real output. (2026-12-24: 3 failed, 360 passed in 4.81s.)
- [x] 6.2 Fix failures. Fix the code, not the tests, unless the test itself is wrong, and explain each case. Never change the refusal or disclaimer text. (2026-12-24: 363 passed after fixes: notes base path in knowledge.py, empty part dir cleanup in sync_core.py, two outdated test expectations in test_knowledge.py.)
- [x] 6.3 Run scripts/sync_core.py --check. (2026-12-24: "Generated skill copies are up to date.", exit 0.)
- [x] 6.4 Add the fonts, sync, render the sample report to PDF outside the repo, and convert the pages to images. Give the PDF path so the user can check the Arabic. Say it looks correct only if actually viewed. (2026-12-24: Noto Naskh Arabic Regular/Bold + OFL added from official Noto/Google Fonts repos, synced; sample PDF at C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-report\sample_report.pdf with page PNGs; 3 pages viewed: Arabic shaping/RTL and tables look correct, fonts embedded; observed clipped last line-chart x-axis label "2026-12-2".)
- [x] 6.5 Test the library with a small synthetic book: build, search in Arabic, search in English, show. (2026-12-24: synthetic book in temp found by both "اشرحلي الفائدة المركبة" and "compound interest"; show returned section 0.)

## Phase 7 - Agent testing

- [x] 7.1 Fix the clipped last x-axis label in the line chart, add a small test, run pytest, sync, and re-render the sample PDF outside the repo. (2026-12-25: first label anchored start, last anchored end; 364 passed; sample PDF re-rendered to `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-report\sample_report.pdf`; page 2 viewed, last label reads `2026-12-23` fully.)
- [x] 7.2 Update docs that still say "written, not tested" only for things actually tested. (2026-12-25: stale status lines in README, docs, AGENTS.md, CLAUDE.md, core references/assets/scripts, sync_core.py, and test headers now report verified pytest 364 passed, sync check clean, and visually checked sample PDF. Agent installs and live behavior remain marked unverified; synced and re-ran pytest.)
- [x] 7.3 Install the OpenCode plugin in a new folder outside the repo the way an end user would; confirm all six skills are listed; fix any failure and explain. (2026-12-25, OpenCode 2.6.7, isolated state: fresh folder `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-oc-e2e2`, ran `opencode plugin add "github:mostafaibrahem847-sudo/Ai-For-Investment#main"`. First tried the subdirectory spec `#main::path:adapters/opencode`; install exited 0 but the plugin failed to load (`/api/plugin` -> `ai-for-investment:failed`, logs `ENOENT ... skills`) because npm packed only the adapter subfolder. Fixed by exporting `adapters/opencode/index.ts` from the root `package.json` and adding `adapters` to its `files` (commit 44ac878), then reinstalled: plugin `active`, `/api/skill` listed all six skill ids with `SKILL.md` inside the installed package. Also verified a project-local copy under `.opencode\plugins\ai-for-investment` in `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-opencode-user` is auto-discovered with all six skills. README and docs updated.)
- [x] 7.4 Give exact steps to open a fresh OpenCode session in that folder; do not run the behavior questions. (2026-12-25: steps given for `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-opencode-user` where the plugin sits in `.opencode\plugins\ai-for-investment`; plugin discovery there was verified via `opencode serve` with isolated state and all six skills listed. Interactive TUI session not launched and behavior questions not run.)

## Phase 8 - CBE rejection

- [x] 8.1 Reproduce the CBE block with a single request and record the exact response; do not bypass any block, spoof a browser, or retry aggressively. (2026-12-25: one live request via `python core/scripts/cbe_fetch.py "https://www.cbe.org.eg/en/economic-research/statistics"`. CBE returned HTTP 200, `content_type: text/html`, body `<html><head><title>Request Rejected</title></head>\n<body>The requested URL was rejected. Please consult with your administrator.<br/><br/>\nYour support ID is 6c6d95ec-e0f7-4625-acae-58e9d1fb036e<br/><br/><a href='javascript:history.back();'>[Go Back]</a></body></html>\n`. Not retried, no bypass. `cbe_fetch.py` previously returned this block page as success; it now detects `Request Rejected` WAF pages in both `robots.txt` and page bodies and raises `CBEFetchError` with the support ID, and the CLI exits 1. Covered by fake-opener tests using the exact captured body; no second live request was made.)
- [x] 8.2 If blocked, say so clearly in the report and ask the user for a CBE file or pasted text, with the page link and what to copy; extract and confirm as usual. (2026-12-25: `core/references/data-sources.md`, `core/references/report-layout.md`, `docs/data-sources.md`, and `skills/market-overview/SKILL.md` now require stating the CBE block with the page link and exact error in the report summary/section and data gaps, marking affected figures `missing` with the block reason, and asking the user for a CBE file or pasted text with the page link and what to copy: the section, table, or figure with its date, or a saved page PDF/screenshot; supplied values are extracted and confirmed as usual. `tests/test_missing_conflict_blocked.py` checks these markers and that the fetcher refuses a blocked page.)

## Phase 9 - Output folder

- [x] 9.1 Each report creates one folder outside the repo: `<workspace>/<report-name-date>/` containing `html/` (with `index.html`), `pdf/`, and the data and manifest files. (2026-12-25: `core/scripts/ai4i/report_package.py` + `core/scripts/build_report.py` create `<workspace>/<report-name-date>/` with `report.json`, `manifest.csv`, `html/index.html`, `pdf/<name>.pdf`; workspace from `--workspace`, `AI4I_WORKSPACE`, or `~/.ai4i/reports`; inside-git paths refused; invalid report writes nothing; PDF failure keeps HTML/data and names the folder. `tests/test_report_package.py`; pytest 377 passed.)
- [x] 9.2 Tell the user the full folder path. (2026-12-25: `build_report.py` prints `Report folder: <full path>`, `HTML: ...`, `PDF: ...`; docs require the end-user reply to state the full folder path; tested in `test_cli_prints_full_folder_path`.)

## Phase 10 - Interactive HTML

- [x] 10.1 Generated by a script from `report.json`, never handwritten by the model; self-contained, works offline, no CDN, Arabic RTL, works on mobile, keyboard accessible. (2026-12-25: `report.render_interactive_html(payload)` uses `core/assets/report-interactive.html`, `.css`, `.js` with inline fonts/CSS/JS/SVG and `dir="rtl"`, viewport meta, 44px touch targets, focus-visible styles, reduced-motion rule; `report_package.py` writes it to `html/index.html`. Tests check no external script/link/img/font/CDN, RTL, mobile and keyboard markers, escaping, and offline package output. Browser screenshot check is tracked in 13.2; not yet opened in a browser.)
- [x] 10.2 Interactive bar, line and pie charts (hover/click details, show/hide series) and clickable diagrams. Pie charts only for real part-of-whole sourced data, never a suggested portfolio allocation. (2026-12-25: `charts.py` adds pie and multi-series bar/line SVG with focusable data points; `report.py` validates pie positivity/at-least-two parts and rejects allocation wording (`PIE_ADVICE_MARKERS`/`PIE_ADVICE_RE`) and pie `series`, validates hypothetical-only diagrams with unique node ids and valid edges; interactive chart points respond to pointerover/click/focusin, legend `<button aria-pressed>` toggles series, diagram nodes are buttons showing node detail. Tests in `tests/test_charts.py`, `tests/test_report.py`, `tests/test_interactive_report.py`; pytest 413 passed.)
- [x] 10.3 No data means no data chart: show the gap. Concept diagrams may use clearly labelled hypothetical examples. The PDF stays static and includes the same charts. (2026-12-25: empty `charts` keeps the section with `مفيش بيانات كفاية للرسم البياني` and points to data gaps, in both static and interactive HTML; diagrams require `hypothetical: true` and render `مثال افتراضي`; static `render_html` includes bar/line/pie/multi-series charts and diagram details with no script or toggle buttons. Covered in `tests/test_interactive_report.py`.)

## Phase 11 - Learn business series

- [x] 11.1 New skill `learn-business`, routed from the main router. Three levels: beginner, intermediate, advanced. Lessons start with: business model, revenue and cost, profit, cash flow, break-even, financial statements, debt, market and competition. (2026-12-26: `skills/learn-business/SKILL.md` + `curriculum.json` with 3 levels and 8 original lessons in that order; router table/description, routing fixture, `test_skill_rules.py`, and `test_routing.py` updated; `learn_business.py` validates levels, lessons, ids, edges, and quiz ranges before rendering.)
- [x] 11.2 Each lesson: short explanation, interactive diagram, hypothetical example, 3-5 quiz questions, further reading. Original content only, no copied book text, each lesson marked `needs-human-review`. (2026-12-26: all 8 lessons have 2-paragraph explanation, clickable diagram nodes with details and edges, example labeled `مثال افتراضي`, 4 quiz questions with explanations, further reading names only, and `needs_human_review: true`; page shows `needs-human-review` on every lesson; no external URLs in the page; `tests/test_learn_business.py` checks structure, validation failures, offline/RTL markers.)
- [x] 11.3 Levels unlock by quiz score, with an option to skip. Save progress in the browser, and still work if storage is unavailable. (2026-12-26: page JS `scoreQuiz` passes at >=70%; intermediate unlocks after all 3 beginner lessons pass, advanced after all 3 intermediate lessons pass; locked levels have a skip button; progress saved to `localStorage` under `ai4i-learn-business-v1` and filled from saved scores on reload; blocked storage shows a note and keeps working in memory. Playwright test in installed Edge exercised scoring, keyboard diagram activation, level unlocking, reload persistence, skip, incomplete-quiz prompt, and blocked-storage fallback; 431 passed; screenshot check still tracked in 13.2.)

## Phase 12 - Skills integration

- [x] 12.1 Update the router and report skills so they produce the folder with HTML and PDF. (2026-12-26: router table, new "Report folder output" section, and self-contained files list updated; `market-overview`, `nbe-products`, `technical-analysis`, and `sharia-membership` now run `scripts/build_report.py --data ... --workspace ... [--manifest ...]`, deliver `<workspace>/<report-name-date>/` with `report.json`, `manifest.csv`, `html/index.html`, `pdf/<report-name-date>.pdf`, state the full folder path, and keep CBE/blocked-data markers; pie/allocation, hypothetical diagrams, and gap rules added; `explain-term` stays chat-only with no report folder or PDF; README and `docs/skills.md` outputs updated. Existing skill-rule tests pass.)

## Phase 13 - Verify and release

- [x] 13.1 Tests for the folder layout, pie chart, offline HTML (no external URLs in assets), RTL, quiz scoring, and missing data. (2026-12-26: added `test_html_assets_have_no_external_urls_or_resource_tags` in `tests/test_interactive_report.py`, which scans every shipped `core/assets` HTML/CSS/JS file for `http(s)://`, `@import`, `url(http`, `<script src`, and `<link`, and `test_report_skills_build_one_folder_with_html_and_pdf` in `tests/test_skill_rules.py`, which checks the four report skills reference `build_report.py`, `html/index.html`, `pdf/`, `--workspace`, and the full folder path instead of `render_report.py`. Existing tests already covered folder layout (`tests/test_report_package.py`), pie/allocation rejection (`tests/test_charts.py`, `tests/test_interactive_report.py`), RTL and missing-data gaps, and quiz scoring/unlock/skip (`tests/test_learn_business.py`). Full suite: 436 passed.)
- [x] 13.2 Open the HTML in the installed Chrome or Edge, click through it, take screenshots. Claim it works only for what was actually viewed. (2026-12-26: built a synthetic report folder at `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-phase13\workspace\نظرة-على-السوق-المصري-بيانات-تجريبية-2026-12-23\` from the fixture plus temporary pie, multi-series, and diagram examples, and the learning page at `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-phase13\learn-business.html`. Opened both via Playwright in installed Chrome at 1280x1000 and mobile 390x844. Clicked chart points, hid/showed a series, clicked and keyboard-activated diagram nodes, passed beginner quizzes to unlock intermediate, and skipped the locked advanced level; no console/page errors, no external requests, and zero horizontal mobile overflow. Added screen-only table cell wrapping to `core/assets/report-interactive.css` after the first mobile screenshot showed clipped table cells. Screenshots saved in `C:\Users\ALArab\AppData\Local\Temp\opencode\ai4i-screens\`: `report-desktop-top.png`, `report-pie-chart.png`, `report-multiseries-active.png`, `report-multiseries-series-hidden.png`, `report-diagram.png`, `report-mobile-top.png`, `report-mobile-charts.png`, `learn-top.png`, `learn-quiz-passed.png`, `learn-intermediate-unlocked.png`, `learn-advanced-skipped.png`, `learn-mobile-top.png`. Viewed: the report desktop top, pie, multi-series active/hidden, diagram, mobile top/charts, and learning page top, quiz passed, intermediate unlocked, advanced skipped, mobile top. Also generated the enriched 5-page sample PDF and checked `%PDF-` and page count, but did not view its pages; the multi-series re-shown state was asserted in script but not screenshotted/viewed. All checked pages used synthetic temporary data.)
- [ ] 13.3 Bump the version, push, update the global OpenCode plugin. Finish with what was done, what was verified, what failed, and screenshot paths.

## Final

- [x] Show PROGRESS.md, test results, what was not verified, and notes needing review.
