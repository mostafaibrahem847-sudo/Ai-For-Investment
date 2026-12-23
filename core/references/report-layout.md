# Report layout

Status: written, not tested (2026-12-23).

How `core/scripts/ai4i/report.py` turns a validated `report.json` into an Arabic RTL HTML document and PDF.

## Files

| File | Role |
| --- | --- |
| `core/assets/report.html` | HTML skeleton with `$title`, `$as_of`, `$css`, `$content`, `$disclaimer_top`, `$disclaimer_bottom` placeholders. |
| `core/assets/report.css` | RTL print stylesheet. Font stack falls back to installed Arabic-capable fonts until Noto Naskh Arabic is added under `core/assets/fonts/`. |
| `core/references/disclaimer.txt` | Short Arabic disclaimer, placed at the very start and the very end of every report. |
| `core/scripts/ai4i/charts.py` | Inline SVG bar and line charts (no external chart library). |
| `core/scripts/render_report.py` | CLI: `python scripts/render_report.py --data report.json --out report.pdf`. |

Generated copies of `scripts/`, `references/`, and `assets/` live inside each skill. Edit `core/` and run `python scripts/sync_core.py`.

## Page order

1. **Cover header** - disclaimer (first thing in the report), brand line, report title, report date `as_of`.
2. **Quick summary** - the `summary` bullets; this is the one-page summary that comes first.
3. **Narrative sections** - each `sections[]` entry: `heading`, `paragraphs`, `bullets`.
4. **Figures and sources table** - all `figures[]`: label, value, unit, figure date, source link, status text plus note or reason. Status `missing` shows an em dash and never a number.
5. **Charts** - one figure per `charts[]` entry: inline SVG plus a caption naming the unit, the source with link, and the chart date.
6. **Data gaps** - generated from `validate.data_gaps(figures)`, so old, conflicting, and missing entries always appear together here. When there are none, the section says so.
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

## Fonts (pending manual download)

`core/assets/fonts/` is empty except for a README. To embed Noto Naskh Arabic:

1. Download `NotoNaskhArabic-Regular.ttf`, `NotoNaskhArabic-Bold.ttf`, and `OFL.txt` under the SIL Open Font License 1.1 from the official Noto fonts distribution.
2. Place them in `core/assets/fonts/`.
3. Run `python scripts/sync_core.py` and regenerate the PDF.

Until then the template uses the fallback stack and the Arabic rendering has not been visually verified. After any template or font change, open the PDF (or rendered page images) and check Arabic shaping, RTL direction, tables, and charts by eye.

## PDF conversion

`report.render_pdf(payload, out_path)` validates the document, renders the HTML, and converts it with Playwright driving an installed Chrome or Edge first (`executable_path`), falling back to Playwright's own Chromium only when no installed browser is found. If Playwright is missing, no installed Chrome/Edge exists, or Chromium is not installed, it raises `ReportRenderError` with instructions to ask the user before installing or downloading anything, and writes nothing. HTML rendering works without Playwright.

Dependencies: `core/scripts/requirements.txt` (`playwright`, `pypdf`). Neither has been installed in this revision.
