# Report layout

Status: rendered PDF visually checked (2026-12-25); layout and rendering covered by pytest.

How `core/scripts/ai4i/report.py` turns a validated `report.json` into an Arabic RTL HTML document and PDF, and how `core/scripts/ai4i/report_package.py` builds the output folder.

## Files

| File | Role |
| --- | --- |
| `core/assets/report.html` | HTML skeleton with `$title`, `$as_of`, `$css`, `$content`, `$disclaimer_top`, `$disclaimer_bottom` placeholders. |
| `core/assets/report.css` | RTL print stylesheet. Fonts are Noto Naskh Arabic Regular/Bold in `core/assets/fonts/` (SIL OFL 1.1). |
| `core/references/disclaimer.txt` | Short Arabic disclaimer, placed at the very start and the very end of every report. |
| `core/scripts/ai4i/charts.py` | Inline SVG bar and line charts (no external chart library). |
| `core/scripts/render_report.py` | CLI: `python scripts/render_report.py --data report.json --out report.pdf`. |
| `core/scripts/ai4i/report_package.py` | Builds `<workspace>/<report-name-date>/` with `html/index.html`, `pdf/<name>.pdf`, `report.json`, and `manifest.csv`. |
| `core/scripts/build_report.py` | CLI: `python scripts/build_report.py --data report.json --workspace <workspace> [--manifest manifest.csv] [--name name]`; prints the full folder path. |

Generated copies of `scripts/`, `references/`, and `assets/` live inside each skill. Edit `core/` and run `python scripts/sync_core.py`.

## Output folder

Each report gets one folder outside the repository:

```text
<workspace>/<report-name-date>/
  report.json
  manifest.csv
  html/index.html
  pdf/<report-name-date>.pdf
```

`<workspace>` is `--workspace`, else `AI4I_WORKSPACE`, else `~/.ai4i/reports`. A
workspace or output folder inside any git repository is refused before anything
is written. The slug is the report title (or `--name`) cleaned of unsafe filename
characters plus `as_of`; an existing suffix is not repeated. `manifest.csv` is
always written (header only when no manifest rows were supplied). `report.json`
is validated before the folder is created. If PDF rendering fails, the HTML and
data stay in the folder and the error names that folder. The CLI prints the full
folder, HTML, and PDF paths, and that full folder path is what the end-user reply
states.

## Page order

1. **Cover header** - disclaimer (first thing in the report), brand line, report title, report date `as_of`.
2. **Quick summary** - the `summary` bullets; this is the one-page summary that comes first.
3. **Narrative sections** - each `sections[]` entry: `heading`, `paragraphs`, `bullets`.
4. **Figures and sources table** - all `figures[]`: label, value, unit, figure date, source link, status text plus note or reason. Status `missing` shows an em dash and never a number.
5. **Charts** - one figure per `charts[]` entry: inline SVG plus a caption naming the unit, the source with link, and the chart date.
6. **Data gaps** - generated from `validate.data_gaps(figures)`, so old, conflicting, and missing entries always appear together here. When there are none, the section says so. When a source was blocked (for example a CBE `Request Rejected` WAF page), the summary or a section states that clearly with the page link and error, and the figures stay missing with the block reason.
7. **Risks and what the data does not tell us** - the required `risks` bullets.
8. **Terms** - optional table of `terms[]` explaining difficult words in simple Egyptian Arabic.
9. **Sources** - id, title (linked), full link, access date for every source.
10. **Footer** - disclaimer again (last thing in the report) and the brand line.

## Visual rules

- `<html lang="ar" dir="rtl">`; body text is simple Egyptian Arabic.
- All dynamic text and attributes are HTML-escaped. Chart SVG is generated only by `charts.py`.
- A4 portrait; Playwright print margins 18 mm top/bottom and 16 mm left/right; `print_background` enabled.
- Tables break between rows, chart figures avoid breaking inside (`break-inside: avoid`).
- Palette is neutral (slate/navy on white, amber-tinted disclaimer box). No green/red buy or sell coloring.
- Every number shown on the page comes from `figures[]` or `charts[]`; nothing is computed by the model.

## Fonts

`core/assets/fonts/` contains `NotoNaskhArabic-Regular.ttf`, `NotoNaskhArabic-Bold.ttf`,
and `OFL.txt` under the SIL Open Font License 1.1; `core/assets/fonts/README.md` records
their official sources. `report.py` embeds the two TTF files as base64 in the report
HTML, so no font download is needed at render time. After changing fonts or the
template, run `python scripts/sync_core.py`, re-render the PDF, and open the PDF (or
rendered page images) to check Arabic shaping, RTL direction, tables, and charts by eye.

## PDF conversion

`report.render_pdf(payload, out_path)` validates the document, renders the HTML, and converts it with Playwright driving an installed Chrome or Edge first (`executable_path`), falling back to Playwright's own Chromium only when no installed browser is found. If Playwright is missing, no installed Chrome/Edge exists, or Chromium is not installed, it raises `ReportRenderError` with instructions to ask the user before installing or downloading anything, and writes nothing. HTML rendering works without Playwright.

Dependencies: `core/scripts/requirements.txt` (`playwright`, `pypdf`). Both were installed
in a temporary virtual environment outside the repo for the 2026-12-25 test run and
are not vendored here.
