# Skills

Status: written, not tested (2026-12-23).

Six skills ship in v1. Each `skills/<id>/SKILL.md` is self-contained: it carries
all eight hard rules, the exact Arabic refusal from `core/references/refusal.txt`,
the exact Arabic disclaimer from `core/references/disclaimer.txt`, and its own
generated `scripts/`, `references/`, and `assets/`. Every skill's output to the end
user is simple Egyptian Arabic; skill files and repository docs are English plus
the required exact Arabic strings.

## Shared guardrails (all six skills)

1. Never recommend buying, selling, holding, allocating money, a price target, or a
   "best" stock or asset; no recommendation-implying scores or rankings.
2. Any "should I buy / sell / where do I put my money" question, in any wording,
   gets only the exact refusal text, then stop.
3. Technical analysis is descriptive only: trend, volatility, what an indicator
   measures. No entry or exit signals.
4. Sharia screening names the standard and thresholds, shows the calculation, and
   says it is not a fatwa when screening is discussed. v1 does not run screening;
   it shows official EGX33 membership only, with date and link.
5. Never invent or estimate a number. Every number carries a source, link, and date.
6. Missing, old, or conflicting data is flagged next to the number and in a data
   gaps section; both values are shown when sources conflict.
7. All calculations run in scripts, never as model mental math.
8. Every report starts and ends with the short Arabic disclaimer.

## Skills

### `ai-for-investment` (router)

- **Purpose:** answer refusal requests, then route to one specialist skill.
- **Triggers:** any question about investing in Egypt, the EGX, NBE products, CBE
  data, EGX33 membership, technical analysis, or financial terms; or any advice
  question in any wording.
- **Inputs:** the user message.
- **Output:** exact refusal text only (advice), a short Egyptian Arabic scope
  answer, one clarifying question, or a handoff to one specialist.
- **Guardrails:** refusal check first, then routing. Out-of-scope list restated.

### `market-overview`

- **Purpose:** sourced Egyptian market or sector overview PDF, including neutral
  comparisons of asset classes (stocks, gold, silver, certificates, funds).
- **Triggers:** "نظرة على السوق المصري", sector overview, neutral comparison
  between gold/silver/certificates/funds/stocks, market report PDF.
- **Inputs:** allowed user files/text, manual news headline links, optional live CBE
  public pages on request (market-overview counts as CBE request unless the user
  opts out).
- **Output:** validated `report.json` and rendered PDF; chat summary in simple
  Egyptian Arabic with data gaps.
- **Guardrails:** no single-stock live price, no EGX/NBE/FRA automated access, no
  unofficial price sources, no news scraping, no buy/sell/hold language or ranking.

### `nbe-products`

- **Purpose:** explain NBE certificates and NBE fund prices, and produce an NBE-only
  report PDF.
- **Triggers:** "شهادات البنك الأهلي", "صناديق البنك الأهلي", NBE certificate or
  fund questions.
- **Inputs:** user-supplied NBE files, screenshots, or pasted text.
- **Output:** validated `report.json` and rendered PDF, NBE-only labeling, data gaps.
- **Guardrails:** NBE only - not the whole market; no automated NBE access; MCDR
  dropped; listed EGX funds such as KASAB out of scope; no Sharia labels.

### `sharia-membership`

- **Purpose:** check whether a stock appears in the official EGX33 membership list
  supplied by the user, with list date and link.
- **Triggers:** "هل السهم في EGX33", "قائمة الشريعة", EGX33 membership questions.
- **Inputs:** user-supplied official EGX33 membership list (file or pasted text)
  with date and link; stock symbol or name.
- **Output:** "ظاهر" / "مش ظاهر" in the supplied official list with date and link,
  or a request for the official list; not a fatwa.
- **Guardrails:** no private screening calculation, no thresholds from memory, no
  fatwa, never call a stock halal or haram, no unofficial lists, no EGX scraping.

### `technical-analysis`

- **Purpose:** descriptive review of a user-supplied price-history file with
  scripted indicators (simple moving average, daily returns, annualized volatility,
  max drawdown, percentage change) and a PDF report.
- **Triggers:** "حلل لي ملف الأسعار", trend/volatility summary from an uploaded
  price CSV.
- **Inputs:** user-supplied price-history file or pasted table, source link, access
  date.
- **Output:** validated `report.json` with figures and optional inline charts;
  rendered PDF; data gaps.
- **Guardrails:** no live prices, no unofficial price sources, no predictions, no
  targets, no entry/exit levels, no signals; indicators run only by script; short
  series become `missing` indicators with a reason.

### `explain-term`

- **Purpose:** explain one financial term in simple Egyptian Arabic with a short
  clearly labelled hypothetical example.
- **Triggers:** "يعني إيه ...", "اشرحلي ...", questions about returns, volatility,
  liquidity, certificates, etc.
- **Inputs:** one term (Arabic or English).
- **Output:** chat explanation: term, plain meaning, labelled hypothetical example
  ("مثال افتراضي للتوضيح بس، مش رقم حقيقي من السوق"), caveat. Optional report PDF
  only if explicitly requested.
- **Guardrails:** no invented market figures; hypothetical numbers labelled and
  never sourced to a real institution; no recommendation words; Sharia terms route
  to EGX33 membership explanation only.

## Out of scope in v1

Single-company deep reports, company-vs-company comparisons, Saudi/UAE markets,
live single-stock prices, EGX automated access, listed EGX funds such as KASAB,
non-NBE banks and funds, MCDR products, and manual news summaries. Each skill says
so and the router replies briefly in simple Egyptian Arabic.

## Runtime contract

`core/references/report-schema.json`, `core/references/manifest-schema.json`,
`core/references/report-layout.md`, `core/references/hard-rules.md`, and
`core/references/data-sources.md`. Generated copies inside each skill must match
`core/`; `python scripts/sync_core.py --check` verifies them.
