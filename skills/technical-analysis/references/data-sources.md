# Data-source policy

Status: policy written; fetcher rules unit-tested with fake openers (2026-12-25). No live source fetch was run; robots.txt observations are from the 2026-12-22 research capture.

This is the reference copy carried by every skill. The full audit, links, and observed responses are in `docs/data-sources.md`.

## Allowed in v1

| Source | How it is used | Limits |
| --- | --- | --- |
| User-supplied files (PDF, screenshot, pasted text, CSV) | Optional. Extract proposed values with `scripts/ai4i/extract.py`, show them, and use only values the user confirms. | Unreadable values stay empty. User files stay in the session workspace outside the repository. |
| Central Bank of Egypt (CBE) public pages | Live fetch only when the user explicitly asks for CBE data. A market-overview request counts as a request for CBE unless the user opts out. Run `python scripts/cbe_fetch.py <https://www.cbe.org.eg/...>` one URL per call. | `robots.txt` is checked live; no crawling, no caching, no disk writes, no `/sitecore`; cite "Central Bank of Egypt" with the URL and fetch date. Disable with `AI4I_CBE_FETCH=0`. |
| News headlines | Manual text and links supplied or quoted by the user only. | No automated news scraping. |

## Off in v1

- **EGX automated access:** off until written permission. No scraping, no bypassing the WAF challenge, no BFF endpoints, no caching, no redistribution, no live single-stock price.
- **NBE automated access:** user-supplied files only. NBE funds only, never the whole market; MCDR is dropped; listed EGX funds such as KASAB are out of scope.
- **FRA automated access:** user-supplied files only.
- **Sharia membership data:** official EGX33 membership from a user-supplied official list only, with list date and link. No screening calculation of our own; say it is not a fatwa. Never call a stock halal or haram.
- **Unofficial price sources:** no Yahoo, Stooq, Gold API, Mubasher, or similar sources for prices, gold, silver, or funds.
- **Committed data:** never commit fetched data or user files; keep workspaces and generated PDFs outside the repository.

## Confirmation flow for user files

1. Build `manifest.csv` with `scripts/ai4i/manifest.py`: `id`, `file_name`, `file_type`, `title`, `url`, `accessed`, `notes`.
2. Ask the user only for a missing source link or date that cannot be inferred from the file.
3. Extract proposals with `scripts/ai4i/extract.py`, show the proposed values, and confirm them before any calculation.
4. Never invent, estimate, or silently fill a missing number. Flag missing, old, or conflicting data next to the number and in the data gaps section.

## When a source is blocked or unavailable

Continue with the rest of the report and record the affected figure as `missing` with its reason (for example, "CBE robots.txt disallows this URL"). Offer the user the option to supply the file or page text instead. Never bypass the block.
