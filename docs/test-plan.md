# Test plan

Status: written, not tested (2026-12-23). No pytest run, package install, browser
download, or live fetch was performed for this revision. The test files below are
written and compile-checked only where a local Python was available; nothing here
should be reported as passing until it is actually run.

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
| SVG charts | `tests/test_charts.py` | Bar/line SVG parse as XML, labels/values/title/unit shown, negatives/zero/single point, XML escaping, bad inputs rejected |
| Report contract & HTML | `tests/test_report.py` | Fixture validates; RTL `lang="ar" dir="rtl"`; disclaimer is first and last content twice; sections, figures, charts, gaps, terms, sources; both conflict values; missing shows dash + reason; HTML escaping incl. `$`; 24 invalid-field cases; missing Playwright raises install error without writing a PDF |
| Render CLI | `tests/test_report_cli.py` | Missing file, bad JSON, invalid payload return 1 without output; success delegates and returns 0; required args |
| PDF output | `tests/test_pdf.py` | Skips if Playwright/pypdf missing; otherwise renders fixture PDF, checks `%PDF-` header, size, page count, Latin brand line |
| Agent packaging | Not automated | Installs/loads for OpenCode, Claude Code, Codex, Pi are not tested; manifests and adapter are checked by reading and later static checks only |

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

## Limits and pending verification

- **Refusal and routing tests are static contract tests.** There is no live LLM
  call in this repository; they verify the trap set, the exact refusal/disclaimer
  text, and the skill instructions. Live model evaluation against all 28 traps and
  routing cases is still required before claiming agent behaviour works.
- **PDF visual check is pending.** After installing Playwright/Chromium (and
  optionally Noto Naskh Arabic fonts into `core/assets/fonts/` and re-syncing), open
  the generated PDF or page images and check Arabic shaping, RTL order, tables,
  charts, and page breaks by eye. No font is bundled yet; CSS falls back to
  installed Arabic-capable fonts.
- **Generated copy checks** are meaningful only after `sync_core.py` is run; the
  suite expects the copies committed with the skills to be in sync.
- **Plugin install tests** for OpenCode, Claude Code, Codex, and Pi are pending
  and documented in `docs/agent-formats.md`.
- **Existing Phase 3 tests** were written earlier and are also marked written, not
  tested; this revision did not run them.
- **Knowledge tests and notes** were written or edited in this revision and were
  not run. All 21 shipped notes are marked `needs-human-review`; their wording and
  suitability as educational copy remain a human-review item.
- **`sync_core.py` build and `--check`** are pending independent verification; the
  build command was run only to regenerate committed copies.
