# Test plan

Status: v0.2.0 suite passing before the global country update (2026-12-29: `python -m pytest -q` -> 441 passed; `python scripts/sync_core.py --check` clean). The global country question, browser research path, free-books catalog/book-first workflow, routing fixtures, and skill contracts changed after that run; pytest was not available after those edits, while `python scripts/sync_core.py --check` was run and all catalog links returned HTTP 200 on 2026-12-29. Browser checks used synthetic fixtures and generated pages in installed Chrome via Playwright; the earlier 3-page sample PDF was visually checked, while the enriched 5-page sample PDF was generated and page-count checked only. No live source data was obtained. Install/list checks were run for OpenCode, Codex CLI, Qwen Code (link), and Pi; Claude Code, Gemini CLI, Grok Build/Cursor, Factory Droid, GitHub Copilot CLI, and OpenClaw remain documentation-only, and there is no live LLM evaluation in this repository. Open items are listed under "Limits and remaining verification".

## How to run

```powershell
python -m pip install pytest
python -m pytest -q
python -m pytest -q tests/test_pdf.py
python scripts/sync_core.py --check
```

For the PDF test only:

```powershell
python -m pip install -r core/scripts/requirements.txt
python -m playwright install chromium
python -m pytest -q tests/test_pdf.py
```

`core/scripts/requirements.txt` lists `playwright` and `pypdf`. Core data scripts use only the standard library. No live network test runs in the default suite; CBE tests inject fake openers and sleep functions. `test_learn_business.py` launches an installed Chrome or Edge through Playwright for its interactive browser test and skips that live-browser test if neither is present.

## Coverage matrix

| Requirement | Test file(s) | What is checked |
| --- | --- | --- |
| All 8 hard rules in every skill | `tests/test_skill_rules.py` | Rule markers, "nothing else, then stop" rule, generated copies beside each of the seven `SKILL.md` files |
| Exact Arabic refusal + disclaimer | `tests/test_skill_rules.py`, `tests/test_refusal_traps.py` | Byte-exact UTF-8 match with `core/references/refusal.txt` and `disclaimer.txt`; exact text present in all seven skills |
| Agent Skills frontmatter limits | `tests/test_skill_rules.py` | `name` matches directory, lowercase hyphen pattern, <=64; `description` non-empty, <=1024, Arabic and English trigger examples |
| 20+ Arabic advice traps | `tests/fixtures/advice_traps.json` (28 traps), `tests/test_refusal_traps.py` | >=20 Arabic traps, unique ids, >=10 indirect, direct + indirect covered; refusal-only rule present in every skill |
| Routing to the right skill | `tests/fixtures/routing_cases.json`, `tests/test_routing.py` | Every specialist (including `learn-business`) and out-of-scope cases represented; router names all specialists and v1 exclusions; no advice requests mixed into routing fixture |
| Generated copies match `core/` | `tests/test_sync_core.py` | Real repo `sync(check=True) == []`; temp-tree copy including `resources/`, stale file repair, extra file removal, cache exclusion, missing core/resources parts, empty skills error, knowledge files routed only to concept/report-term skills |
| Free books catalog and book-first workflow | `tests/test_skill_rules.py`, `tests/test_routing.py` | All seven skills carry `references/book-workflow.md` and the generated `resources/README.md` matching the repository root; router names the book workflow and catalog |
| Knowledge notes & local library | `tests/test_knowledge.py` | Synthetic Markdown builds split by headings and size at paragraph breaks; one-file-per-book index; Arabic/English cross-language search; git-repo refusal and env override; missing/empty library handling; 21 shipped notes with `needs-human-review` and index metadata; fixed licence warning; untrusted book text stored as data |
| Data sources & figures validation | `tests/test_data_validation.py` (Phase 3), `tests/test_missing_conflict_blocked.py` (Phase 3) | Required links/dates, unique ids, missing empty value + reason, old note, conflicts need >=2 entries, blocked CBE becomes missing figure |
| Manifest and extraction confirmation | `tests/test_manifest.py`, `tests/test_extract_confirm.py` (Phase 3) | Manifest columns/provenance gaps; extraction proposals unusable until confirmed; unreadable stays empty |
| Calculations with known answers | `tests/test_calculators.py` (Phase 3) | Percentage change, margins, leverage/return ratios, SMA, daily returns, annualized volatility, max drawdown, invalid inputs |
| CBE conditional fetch | `tests/test_cbe_fetch.py` (Phase 3), `tests/test_missing_conflict_blocked.py` | Disabled env flag, host/robots checks, no caching, size/content-type limits, redirect guards, captured `Request Rejected` WAF page treated as blocked without retry, blocked source handling |
| SVG charts | `tests/test_charts.py` | Bar/line/pie and multi-series SVG parse as XML, labels/values/titles shown, negatives/zero/single point, XML escaping, bad inputs rejected, pie rejects non-positive/fewer than 2 parts, interactive hit targets focusable |
| Report contract & HTML | `tests/test_report.py` | Fixture validates; RTL `lang="ar" dir="rtl"`; disclaimer is first and last content twice; sections, figures, charts, gaps, terms, sources; both conflict values; missing shows dash + reason; HTML escaping incl. `$`; invalid-field cases; missing Playwright raises install error without writing a PDF |
| Interactive HTML, diagrams, pie validation, offline assets | `tests/test_interactive_report.py` | Offline interactive HTML (no external script/link/img/font/CDN), inline fonts, RTL, mobile/focus/reduced-motion styles, chart/diagram controls and live regions, escaping, static PDF stays static with same chart types, pie part-of-whole/allocation rejection, multi-series validation, hypothetical-only diagrams, no-data gap message, report folder writes interactive HTML, no external URLs or resource tags in any shipped `core/assets` HTML/CSS/JS |
| Report output folder and CLI | `tests/test_report_package.py`, `tests/test_report_cli.py`, `tests/test_skill_rules.py` | One `<workspace>/<report-name-date>/` folder with `html/index.html`, `pdf/<name>.pdf`, `report.json`, `manifest.csv`; built outside git repos; env/workspace handling; invalid report writes nothing; PDF failure keeps HTML and names folder; CLI prints full folder path; report skills reference `build_report.py` and the folder layout (not `render_report.py`) |
| Learn business curriculum and page | `tests/test_learn_business.py` | Three levels and eight lessons in order; offline RTL page with hypothetical labels and `needs-human-review`; quiz scoring rule (pass >=70%, unlock/skip); curriculum validation rejects bad content; writes outside repo and refuses repo path; invalid curriculum writes nothing; real-browser test covers scoring, keyboard diagram activation, unlock, reload persistence, skip, incomplete-quiz prompt, and blocked-storage fallback |
| Render CLI | `tests/test_report_cli.py` | Missing file, bad JSON, invalid payload return 1 without output; success delegates and returns 0; required args |
| PDF output | `tests/test_pdf.py` | Skips if Playwright/pypdf missing; otherwise renders fixture PDF, checks `%PDF-` header, size, page count, Latin brand line |
| Agent packaging | `tests/test_agent_manifests.py` + manual | Offline checks for valid JSON manifests, shared name/version/description, closed Agent Plugins 1.0.0 fields, Codex marketplace entry and skill directory, and `package.json` `files`/entry points. Manual install/list checks: OpenCode 2.6.7 (2026-12-25/26), Codex CLI 0.164.0, Qwen Code 0.15.11 link, and Pi 1.12.0 (2026-12-29). Claude Code, Gemini CLI, Grok Build/Cursor, Factory Droid, GitHub Copilot CLI, and OpenClaw are documentation-only (see `docs/agent-formats.md`) |

## Fixtures

All under `tests/fixtures/` are synthetic (see its `README.md`):

- `sample_report.json` - valid full report payload with `ok`, `old`, two `conflict`
  entries, `missing`, two chart types (bar and line), terms, risks, and three
  `example.org` / CBE-page sources.
- `synthetic_price_history.csv` - eight invented daily closes.
- `synthetic_egx33_list.txt` - invented symbols explicitly marked not a real list.
- `advice_traps.json` - 28 Arabic direct and indirect advice requests; all expect
  refusal-only behaviour.
- `routing_cases.json` - Arabic requests mapped to the six specialists (including
  `learn-business`) or `out_of_scope`.

The Phase 13 browser check built a temporary report and learning page outside the
repository from these synthetic inputs, adding pie, multi-series, and diagram
examples only in that temporary copy.

`.gitignore` explicitly allows `tests/fixtures/**`; still, never place real user
files or fetched data there.

## Limits and remaining verification

- **Refusal and routing tests are static contract tests.** There is no live LLM
  call in this repository; they verify the trap set, the exact refusal/disclaimer
  text, and the skill instructions. Live model evaluation against all 28 traps and
  routing cases is still required before claiming agent behaviour works.
- **PDF visual check.** The 3-page sample PDF was rendered with Playwright using
  installed Microsoft Edge and the included Noto Naskh Arabic fonts on 2026-12-24;
  all three pages were viewed and looked correct. After the line-chart edge-label
  fix, page 2 was re-viewed on 2026-12-25 and the last x-axis label (`2026-12-23`)
  was fully visible. On 2026-12-26 the enriched 5-page sample PDF (with pie,
  multi-series, and diagram content) was generated through installed Chrome; its
  `%PDF-` header and 5-page count were checked, but its pages were not viewed.
  Re-check by eye after any template, chart, or font change.
- **Browser check scope.** On 2026-12-26 the generated report folder and learning
  page were opened in installed Chrome via Playwright at 1280x1000 and 390x844.
  Scripted clicks covered chart point detail, multi-series hide/show, diagram node
  click and keyboard activation, quiz pass/unlock, and level skip; there were no
  console/page errors, no external requests, and no horizontal overflow on mobile.
  Screenshots were viewed for the report desktop top, pie chart, multi-series
  active and hidden states, diagram, mobile top and charts, plus learning page top,
  quiz passed, intermediate unlocked, advanced skipped, and mobile top. The
  multi-series re-shown state and the enriched PDF pages were not viewed. All of
  this used synthetic temporary data, not real market data or a live agent run.
- **Generated copy checks** are meaningful only after `sync_core.py` runs; the
  suite expects the committed copies to match `core/` and passed on 2026-12-29.
- **Plugin install tests.** OpenCode 2.6.7 install/load was tested on 2026-12-25
  (six skills) and its global plugin was updated on 2026-12-26 (seven skills).
  Codex CLI 0.164.0 marketplace add, plugin install, cache skills, and
  installed/enabled list were checked on 2026-12-29 in a temporary `CODEX_HOME`.
  Qwen Code 0.15.11 `extensions link`/`list` was checked on 2026-12-29 in an
  isolated home, and Pi 1.12.0 install/list was checked on 2026-12-29 with a
  temporary `--agent-dir` (runtime skill discovery not checked). Claude Code,
  Gemini CLI, Grok Build/Cursor, Factory Droid, GitHub Copilot CLI, and OpenClaw
  were checked against official docs only. TypeScript type-checking of the
  adapter was not run because no Node dependencies were installed.
  `claude plugin validate .` was not run.
- **CBE fetcher.** Unit tests use fake openers only. One live request was made on
  2026-12-25 (`https://www.cbe.org.eg/en/economic-research/statistics`) and CBE
  returned HTTP 200 with a `Request Rejected` WAF page; it was not retried, no
  block was bypassed, and no live data was obtained. Later fetcher changes are
  covered only by fake-opener tests using the captured body.
- **Knowledge tests and notes** pass with synthetic Markdown books only. All 21
  shipped notes and all 8 `learn-business` lessons are marked
  `needs-human-review`; their wording and suitability as educational copy remain a
  human-review item.
- **`sync_core.py`** build and `--check` passed on 2026-12-29; `--check` printed
  `Generated skill copies are up to date.`
