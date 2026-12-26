# Fonts

Status: verified 2026-12-24.

- `NotoNaskhArabic-Regular.ttf`
- `NotoNaskhArabic-Bold.ttf`
- `OFL.txt`

Downloaded from the official Noto fonts repository (`notofonts/notofonts.github.io`,
`fonts/NotoNaskhArabic/hinted/ttf`) and Google Fonts (`ofl/notonaskharabic/OFL.txt`).
Licensed under the SIL Open Font License 1.1; see `OFL.txt`.

`report.py` embeds the two TTF files as base64 in the report HTML so the rendered PDF
uses Noto Naskh Arabic. Run `python scripts/sync_core.py` after changing them.
