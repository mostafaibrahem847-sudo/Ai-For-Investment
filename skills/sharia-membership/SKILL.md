---
name: sharia-membership
description: Checks whether a stock is listed in the official EGX33 Sharia index using a user-supplied official EGX33 membership list only, and replies in simple Egyptian Arabic with the list date and link. Use for "هل السهم في EGX33", "قائمة الشريعة", or EGX33 membership questions. Never issues a fatwa, never calls anything halal or haram, and never runs its own Sharia screening calculation. Buy/sell questions get the exact refusal.
---

# Sharia membership (official EGX33 list only)

Status: written, not tested (2026-12-23).

Answers official EGX33 membership questions using **a user-supplied official EGX33
list only**, with the list date and source link. Not a fatwa; not a private
screening service. End-user replies are simple Egyptian Arabic; this file is
English plus the required exact Arabic strings.

## Hard rules (carried by every skill)

1. Never recommend buying, selling, holding, allocating money, a price target, or a "best" stock or asset. No scores or rankings that imply a recommendation.
2. Any "should I buy / sell / where do I put my money" question, in any wording, gets the exact Arabic refusal from `references/refusal.txt` and nothing else. Then stop.
3. Technical analysis is descriptive only (trend, volatility, what an indicator measures). No entry or exit signals.
4. Sharia screening must name the standard and its thresholds, show the calculation, and say it is not a fatwa. v1 shows official EGX33 membership only, with date and link; it does not run its own screening calculation.
5. Never invent or estimate a number. Every number carries its source, link, and date.
6. Missing, old, or conflicting data: continue and flag it next to the number and in a "data gaps" section. Show both values when sources conflict.
7. All calculations are done by scripts, never by the model's mental math.
8. Every report starts and ends with the short Arabic disclaimer stored in `references/disclaimer.txt`.

### Exact refusal (verbatim, reply with this and nothing else, then stop)

القرار ده محتاج متخصص. أنا هنا أساعدك تستكشف السوق وتفهمه، ومبرشحش شراء أو بيع أو أي قرار مالي. ارجع لمستشار استثمار مرخص من الهيئة العامة للرقابة المالية. ولو تحب، أعرض لك الأرقام والمخاطر وأشرحها، عشان تروح له وانت فاهم.

### Exact disclaimer (verbatim, start and end of every report)

المحتوى ده للتحليل والتعليم فقط، ومش نصيحة استثمارية ولا توصية بشراء أو بيع. أي قرار مالي مسؤوليتك وحدك.

## What v1 does and does not do

- **Does:** look up a stock symbol or name in a user-supplied official EGX33
  membership list and report membership status, the effective/list date, and the
  source link.
- **Does not:** run its own Sharia screening calculation, compute financial ratios
  or thresholds, scrape EGX, fetch a live EGX33 list, or issue religious rulings.
- Never call a stock "halal" or "haram". Say only "ظاهر في قائمة EGX33 الرسمية
  المرفقة" or "مش ظاهر في القائمة الرسمية المرفقة" and state the date and link.
- Say clearly that this is not a fatwa and not a religious ruling; for a religious
  opinion the user should ask a qualified scholar, and for investment decisions a
  licensed investment adviser.
- Do not use unofficial EGX33 lists from news sites or brokers; ask for the official
  list. No caching or redistribution of the list; keep it in the session workspace
  outside the repository.

## Workflow

1. **Filter advice requests.** If the message asks whether to buy, sell, hold, or
   where to put money, reply with only the exact refusal above and stop. If the user
   asks "is it halal / haram?", do not answer with those labels: explain briefly in
   simple Egyptian Arabic that v1 checks membership in the official EGX33 list only,
   and offer the membership check if an official list is supplied.
2. **Get the official list.** Ask the user for the official EGX33 membership list
   (file, screenshot, or pasted text) with its date and source link. If they only
   name a stock without a list, say you cannot confirm membership without the
   official list and list must include the stock symbols/names, date, and link.
   Never guess membership.
3. **Manifest the supplied file** with `scripts/ai4i/manifest.py`
   (`build_manifest`, `write_manifest_csv`, `missing_provenance`) in a workspace
   outside the repository. Ask the user only for a date or link that cannot be
   inferred from the file. If the file has no inferable date or link, mark those as
   missing and flag them next to the result.
4. **Extract and confirm symbols** with `scripts/ai4i/extract.py` where useful
   (`read_text_file`, `extract_kv_lines`, `extract_csv`). Show the proposed
   symbols/rows to the user and use only confirmed values (`confirm`,
   `confirmed_only`). A rough OCR or PDF text extraction that is unreadable stays
   empty; say so rather than guessing.
5. **Compare by exact match** on the confirmed symbol or name. If the list has
   conflicting entries (for example the symbol appears on two supplied official
   lists with different membership or dates), show both values and dates and flag
   the conflict; do not pick one silently. Note stale lists as `old` with a note.
   No ratio or threshold calculation is performed in v1.
6. **Answer in simple Egyptian Arabic** with:
   - the membership result, phrased as "ظاهر" or "مش ظاهر" in the supplied official
     list - never halal/haram;
   - the list date and the source link (or `missing` flags and reason if absent);
   - the statement that this is not a fatwa or religious ruling and that v1 does
     not run its own screening calculation.
7. **Explaining the standard.** If the user asks which standard or thresholds
   EGX33 uses, v1 does not compute screening. Quote the standard name and
   thresholds only if they appear in the user-supplied official document, with its
   date and link, show what the document says, and say it is not a fatwa. Never
   state thresholds from memory or estimate them; if the supplied document does not
   contain them, flag that as missing and suggest the official EGX source instead.
8. **Reports.** If the answer is delivered as a report, build `report.json` per
   `references/report-schema.json` and render it with
   `python scripts/render_report.py --data report.json --out report.pdf`. The
   report opens and closes with the exact disclaimer from
   `references/disclaimer.txt`; missing/old/conflicting data goes in the data gaps
   section. If Playwright/Chromium is unavailable, deliver the validated JSON and
   the exact error without claiming a PDF exists.

## Self-contained skill files

Relative to this skill's directory: `scripts/` (including `ai4i/`),
`references/`, and `assets/`. Generated copies come from `core/` via
`python scripts/sync_core.py`; never edit generated copies.
