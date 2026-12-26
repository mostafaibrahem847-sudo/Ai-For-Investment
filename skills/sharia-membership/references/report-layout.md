# Report layout

Status: rendered PDF visually checked (2026-12-25); layout and rendering covered by pytest.

How `core/scripts/ai4i/report.py` turns a validated `report.json` into an Arabic RTL HTML document and PDF, and how `core/scripts/ai4i/report_package.py` builds the output folder.

## Files

| File | Role |
| --- | --- |
| `core/assets/report.html` | HTML skeleton with `$title`, `$as_of`, `$css`, `$content`, `$disclaimer_top`, `$disclaimer_bottom` placeholders. Used for the static PDF. |
| `core/assets/report-interactive.html` | Screen skeleton for interactive HTML with the same placeholders plus `$script`; wraps `report.css`, `report-interactive.css`, and `report-interactive.js` inline. |
| `core/assets/report.css` | RTL stylesheet shared by PDF and interactive HTML. Fonts are Noto Naskh Arabic Regular/Bold in `core/assets/fonts/` (SIL OFL 1.1). |
| `core/assets/report-interactive.css` | Screen, mobile, focus-visible, and reduced-motion styles for interactive charts and diagrams. |
| `core/assets/report-interactive.js` | Offline inline script: chart point details, show/hide series buttons, diagram node details. |
| `core/references/disclaimer.txt` | Short Arabic disclaimer, placed at the very start and the very end of every report. |
| `core/scripts/ai4i/charts.py` | Inline SVG bar, line, and pie charts plus multi-series charts (no external chart library). |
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
5. **Charts** - one figure per `charts[]` entry: inline SVG plus a legend and a caption naming the unit, the source with link, and the chart date. If `charts` is empty, the section stays visible and says there is not enough data for a chart, with the gap noted in data gaps instead of drawing an empty chart. Bar and line charts accept `values` or multi-series `series`; pie charts accept only sourced positive part-of-whole `values` and reject allocation wording.
6. **Diagrams** - optional `diagrams[]` concept diagrams, each clearly labelled `مثال افتراضي` (`hypothetical: true` required). Nodes and edges are listed; in interactive HTML each node is a button showing its detail, while the static PDF lists all node details.
7. **Data gaps** - generated from `validate.data_gaps(figures)`, so old, conflicting, and missing entries always appear together here. When there are none, the section says so. When a source was blocked (for example a CBE `Request Rejected` WAF page), the summary or a section states that clearly with the page link and error, and the figures stay missing with the block reason.
8. **Risks and what the data does not tell us** - the required `risks` bullets.
9. **Terms** - optional table of `terms[]` explaining difficult words in simple Egyptian Arabic.
10. **Sources** - id, title (linked), full link, access date for every source.
11. **Footer** - disclaimer again (last thing in the report) and the brand line.

## Interactive HTML and PDF

`report.render_interactive_html(payload)` validates `report.json` and produces `html/index.html` inside the report folder. It is self-contained and offline: inline CSS, inline JS, inline SVG, and base64-embedded fonts, with no CDN, external stylesheet, script, image, or font. It keeps `<html lang="ar" dir="rtl">` and a mobile viewport, and works on small screens with a horizontal-scroll table wrapper.

- Chart points carry `data-label`, `data-value`, `data-series`, `data-series-name`, `tabindex="0"`, and `role="img"`; pointer hover, click, and keyboard focus update the live `chart-detail` status line.
- Each chart legend has real `<button type="button" aria-pressed="true">` toggles that show or hide a series/slice and announce the state in `chart-detail`.
- Diagram nodes are real buttons that show `data-node-detail` in a live status line; static HTML/PDF shows the same diagram with node details listed.
- Focus-visible outlines, 44px touch targets, and `prefers-reduced-motion` styles are built in. All dynamic text and attributes are HTML-escaped.

`report.render_html(payload)` stays static for the PDF: no script, no interactive buttons, but the same charts (bar, line, pie, multi-series), legends, gap message, and diagram details are rendered. Charts and diagrams are generated only by scripts from `report.json`, never handwritten.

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
