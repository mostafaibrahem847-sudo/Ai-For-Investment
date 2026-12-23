# Fonts (pending manual download)

Status: written, not tested (2026-12-23).

The font files are **not included in this repository**. Do not commit downloads from mirror sites.

Download Noto Naskh Arabic under the SIL Open Font License 1.1 from the official Noto fonts distribution and place these three files in this folder:

- `NotoNaskhArabic-Regular.ttf`
- `NotoNaskhArabic-Bold.ttf`
- `OFL.txt`

Then run `python scripts/sync_core.py` so every skill gets the generated copy, and render the PDF again.

Until then `report.py` embeds no font and `report.css` falls back to installed Arabic-capable fonts (`Segoe UI`, `Tahoma`, `sans-serif`). Arabic shaping and RTL layout have not been visually verified.
