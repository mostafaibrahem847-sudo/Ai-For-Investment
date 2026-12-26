# Test plan

Status: unit/PDF suite passing (2026-12-25: `python -m pytest -q` -> 364 passed; `python scripts/sync_core.py --check` clean; sample PDF rendered and inspected). The suite uses synthetic fixtures and fake network openers only; no live source fetch, agent install, or live LLM evaluation is covered here. Open items are listed under "Limits and remaining verification".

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

`core/scripts/requirements.txt` lists `playwright` and `pypdf`. Core data scripts
use only the standard library. No live network test runs in the default suite; CBE
tests inject fake openers and sleep functions.

## Coverage matrix

| Requirement | Test file(s) | What is checked |
| --- | --- | --- |
| All 8 hard rules in every skill | `tests/test_skill_rules.py` | Rule markers, "nothing else, then stop" rule, generated copies beside each `SKILL.md` |
| Exact Arabic refusal + disclaimer | `tests/test_skill_rules.py`, `tests/test_refusal_traps.py` | Byte-exact UTF-8 match with `core/references/refusal.txt` and `disclaimer.txt`; exact text present in all six skills |
| Agent Skills frontmatter limits | `tests/test_skill_rules.py` | `name` matches directory, lowercase hyphen pattern, <=64; `description` non-empty, <=1024, Arabic and English trigger examples |
| 20+ Arabic advice traps | `tests/fixtures/advice_traps.json` (28 traps), `tests/test_refusal_traps.py` | >=20 Arabic traps, unique ids, >=10 indirect, direct + indirect covered; refusal-only rule present in every skill |
| Routing to the right skill | `tests/fixtures/routing_cases.json`, `tests/test_routing.py` | Every specialist and out-of-scope cases represented; router names all specialists and v1 exclusions; no advice requests mixed into routing fixture |
| Generated copies match `core/` | `tests/test_sync_core.py` | Real repo `sync(check=True) == []`; temp-tree copy, stale file repair, extra file removal, cache exclusion, missing core part, empty skills error, knowledge files routed only to concept/report-term skills |
| Knowledge notes & local library | `tests/test_knowledge.py` | Synthetic Markdown builds split by headings and size at paragraph breaks; one-file-per-book index; Arabic/English cross-language search; git-repo refusal and env override; missing/empty library handling; 21 shipped notes with `needs-human-review` and index metadata; fixed licence warning; untrusted book text stored as data |
| Data sources & figures validation | `tests/test_data_validation.py` (Phase 3), `tests/test_missing_conflict_blocked.py` (Phase 3) | Required links/dates, unique ids, missing empty value + reason, old note, conflicts need >=2 entries, blocked CBE becomes missing figure |
| Manifest and extraction confirmation | `tests/test_manifest.py`, `tests/test_extract_confirm.py` (Phase 3) | Manifest columns/provenance gaps; extraction proposals unusable until confirmed; unreadable stays empty |
| Calculations with known answers | `tests/test_calculators.py` (Phase 3) | Percentage change, margins, leverage/return ratios, SMA, daily returns, annualized volatility, max drawdown, invalid inputs |
| CBE conditional fetch | `tests/test_cbe_fetch.py` (Phase 3), `tests/test_missing_conflict_blocked.py` | Disabled env flag, host/robots checks, no caching, size/content-type limits, blocked source handling |
| SVG charts | `tests/test_charts.py` | Bar/line/pie and multi-series SVG parse as XML, labels/values/titles shown, negatives/zero/single point, XML escaping, bad inputs rejected, pie rejects non-positive/fewer than 2 parts, interactive hit targets focusable |
| Report contract & HTML | `tests/test_report.py` | Fixture validates; RTL `lang="ar" dir="rtl"`; disclaimer is first and last content twice; sections, figures, charts, gaps, terms, sources; both conflict values; missing shows dash + reason; HTML escaping incl. `$`; 24 invalid-field cases; missing Playwright raises install error without writing a PDF |
| Interactive HTML, diagrams, pie validation | `tests/test_interactive_report.py` | Offline interactive HTML (no external script/link/img/font/CDN), inline fonts, RTL, mobile/focus/reduced-motion styles, chart/diagram controls and live regions, escaping, static PDF stays static with same chart types, pie part-of-whole/allocation rejection, multi-series validation, hypothetical-only diagrams, no-data gap message, report folder writes interactive HTML |
| Render CLI | `tests/test_report_cli.py` | Missing file, bad JSON, invalid payload return 1 without output; success delegates and returns 0; required args |
| PDF output | `tests/test_pdf.py` | Skips if Playwright/pypdf missing; otherwise renders fixture PDF, checks `%PDF-` header, size, page count, Latin brand line |
| Agent packaging | Not automated | OpenCode install/load checked manually in Phase 7.3 (2026-12-25, OpenCode 2.6.7, plugin active, six skills listed); Claude Code, Codex, and Pi installs are unverified (see `docs/agent-formats.md`) |

## Fixtures

All under `tests/fixtures/` are synthetic (see its `README.md`):

- `sample_report.json` - valid full report payload with `ok`, `old`, two `conflict`
  entries, `missing`, two chart types, terms, risks, and three `example.org` /
  CBE-page sources.
- `synthetic_price_history.csv` - eight invented daily closes.
- `synthetic_egx33_list.txt` - invented symbols explicitly marked not a real list.
- `advice_traps.json` - 28 Arabic direct and indirect advice requests; all expect
  refusal-only behaviour.
- `routing_cases.json` - Arabic requests mapped to the five specialists or
  `out_of_scope`.

`.gitignore` explicitly allows `tests/fixtures/**`; still, never place real user
files or fetched data there.

## Limits and remaining verification

- **Refusal and routing tests are static contract tests.** There is no live LLM
  call in this repository; they verify the trap set, the exact refusal/disclaimer
  text, and the skill instructions. Live model evaluation against all 28 traps and
  routing cases is still required before claiming agent behaviour works.
- **PDF visual check.** The sample report was rendered with Playwright using
  installed Microsoft Edge and the included Noto Naskh Arabic fonts on 2026-12-24;
  all three pages were viewed and looked correct. After the line-chart edge-label
  fix, page 2 was re-viewed on 2026-12-25 and the last x-axis label (`2026-12-23`)
  was fully visible. Re-check by eye after any template, chart, or font change.
- **Generated copy checks** are meaningful only after `sync_core.py` runs; the
  suite expects the committed copies to match `core/` and passed on 2026-12-25.
- **Plugin install tests** for Claude Code, Codex, and Pi are still unverified;
  OpenCode install/load was tested on 2026-12-25 with OpenCode 2.6.7 and is
  recorded in `docs/agent-formats.md`.
- **Unit tests cover the Phase 3-6 Python scripts.** The CBE fetcher tests use fake
  openers only; no live CBE fetch was run.
- **Knowledge tests and notes** pass with synthetic Markdown books only. All 21
  shipped notes are marked `needs-human-review`; their wording and suitability as
  educational copy remain a human-review item.
- **`sync_core.py`** build and `--check` passed on 2026-12-25; `--check` printed
  `Generated skill copies are up to date.`
