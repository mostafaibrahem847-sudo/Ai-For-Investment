#!/usr/bin/env python3
"""Conditional live fetcher for a few public Central Bank of Egypt pages.

Status: unit-tested with fake openers; one live request on 2026-12-25
returned a WAF "Request Rejected" page with HTTP 200, which the fetcher now
detects and refuses. No block was bypassed and no live data was obtained.

Policy:
- run only when the user explicitly asks for CBE data;
- enabled by default, disable with AI4I_CBE_FETCH=0;
- one URL per call, no crawling, no caching, no disk writes, no /sitecore;
- checks robots.txt live before every fetch and refuses on any doubt;
- cite the Central Bank of Egypt and disclose any transformations.

This module reads HTML only for one URL. It does not parse, cache, or store data.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from typing import Any, Callable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

CBE_ORIGIN = "https://www.cbe.org.eg"
ALLOWED_HOSTS = frozenset({"www.cbe.org.eg", "cbe.org.eg"})
USER_AGENT = "ai-for-investment/0.1 (CBE public pages, user-requested)"
DISABLED_VALUES = frozenset({"0", "false", "off", "no"})
MAX_BYTES = 2_000_000
DEFAULT_TIMEOUT = 15.0
DEFAULT_PAUSE_SECONDS = 1.0
ALLOWED_CONTENT_TYPES = frozenset({"text/html", "text/plain"})


class CBEFetchError(RuntimeError):
    """Raised when a CBE fetch is disabled, disallowed, blocked, or fails."""


BLOCK_MARKERS = (
    "the requested url was rejected",
    "<title>request rejected</title>",
    "please consult with your administrator",
)
_SUPPORT_ID_RE = re.compile(r"support id is\s*([0-9a-f-]+)", re.IGNORECASE)


def blocked_page_reason(text: str) -> str | None:
    """Return a short label when CBE served a WAF rejection page as HTML."""
    lowered = text[:20000].lower()
    if not any(marker in lowered for marker in BLOCK_MARKERS):
        return None
    match = _SUPPORT_ID_RE.search(text[:20000])
    suffix = f" (support ID {match.group(1)})" if match else ""
    return f"Request Rejected WAF page{suffix}"


def is_enabled(environ: Mapping[str, str] | None = None) -> bool:
    """Return False when AI4I_CBE_FETCH is set to a disabled value."""
    source = os.environ if environ is None else environ
    raw = str(source.get("AI4I_CBE_FETCH", "1")).strip().lower()
    return raw not in DISABLED_VALUES


def validate_cbe_url(url: Any) -> str:
    """Allow only https CBE pages outside /sitecore."""
    if not isinstance(url, str) or not url.strip():
        raise CBEFetchError("CBE URL is required")
    if any(ch.isspace() for ch in url.strip()):
        raise CBEFetchError("CBE URL must not contain whitespace")
    cleaned = url.strip()
    parsed = urlsplit(cleaned)
    if parsed.scheme != "https":
        raise CBEFetchError("CBE fetch allows https URLs only")
    if parsed.username is not None or parsed.password is not None:
        raise CBEFetchError("CBE URL must not contain credentials")
    if (parsed.hostname or "").lower() not in ALLOWED_HOSTS:
        raise CBEFetchError("CBE fetch allows cbe.org.eg hosts only")
    try:
        port = parsed.port
    except ValueError as exc:
        raise CBEFetchError("CBE URL has an invalid port") from exc
    if port not in (None, 443):
        raise CBEFetchError("CBE fetch allows the default https port only")
    decoded_path = unquote(parsed.path or "/").replace("\\", "/")
    segments = [segment.lower() for segment in decoded_path.split("/") if segment]
    if decoded_path.lower().startswith("/sitecore") or "sitecore" in segments:
        raise CBEFetchError("CBE /sitecore paths are disallowed by robots.txt")
    return cleaned


class _SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_cbe_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _default_open(url: str, timeout: float) -> Any:
    opener = build_opener(_SafeRedirectHandler())
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,text/plain;q=0.9",
        },
    )
    return opener.open(request, timeout=timeout)


def _response_status(response: Any) -> int | None:
    status = getattr(response, "status", None)
    if status is None and hasattr(response, "getcode"):
        status = response.getcode()
    return status


def _content_type_and_charset(headers: Any) -> tuple[str, str]:
    raw = ""
    if headers is not None:
        try:
            raw = headers.get("Content-Type", "") or ""
        except Exception:
            raw = ""
    parts = [part.strip() for part in str(raw).split(";")]
    content_type = parts[0].lower() if parts and parts[0] else ""
    charset = "utf-8"
    for part in parts[1:]:
        if part.lower().startswith("charset="):
            candidate = part.split("=", 1)[1].strip().strip("\"'")
            if candidate:
                charset = candidate
    return content_type, charset


def _read_body(response: Any, max_bytes: int = MAX_BYTES) -> bytes:
    body = response.read(max_bytes + 1)
    if body is None:
        raise CBEFetchError("Empty CBE response")
    if len(body) > max_bytes:
        raise CBEFetchError("CBE response is larger than the allowed limit")
    return body


def _load_robots(opener: Callable[[str, float], Any], timeout: float) -> RobotFileParser:
    robots_url = f"{CBE_ORIGIN}/robots.txt"
    try:
        response = opener(robots_url, timeout)
        with response:
            status = _response_status(response)
            if status is not None and status != 200:
                raise CBEFetchError(
                    f"CBE robots.txt returned status {status}; refusing to fetch"
                )
            body = _read_body(response)
    except CBEFetchError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise CBEFetchError(
            f"Could not read CBE robots.txt; refusing to fetch: {exc}"
        ) from exc
    decoded = body.decode("utf-8", errors="replace")
    reason = blocked_page_reason(decoded)
    if reason:
        raise CBEFetchError(f"CBE robots.txt returned a {reason}; refusing to fetch")
    parser = RobotFileParser()
    parser.parse(decoded.splitlines())
    return parser


def fetch_cbe_page(
    url: str,
    *,
    opener: Callable[[str, float], Any] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    pause_seconds: float = DEFAULT_PAUSE_SECONDS,
    max_bytes: int = MAX_BYTES,
    environ: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Fetch one allowed CBE page live and return its text (no cache, no files)."""
    if not is_enabled(environ):
        raise CBEFetchError("CBE fetch is disabled (AI4I_CBE_FETCH)")
    target = validate_cbe_url(url)
    open_url = _default_open if opener is None else opener

    robots = _load_robots(open_url, timeout)
    if not robots.can_fetch(USER_AGENT, target):
        raise CBEFetchError("CBE robots.txt disallows this URL")
    if pause_seconds > 0:
        sleep(pause_seconds)

    try:
        response = open_url(target, timeout)
        with response:
            status = _response_status(response)
            if status is not None and status != 200:
                raise CBEFetchError(f"CBE page returned status {status}")
            headers = getattr(response, "headers", None)
            content_type, charset = _content_type_and_charset(headers)
            if content_type not in ALLOWED_CONTENT_TYPES:
                raise CBEFetchError(
                    f"Unsupported CBE content type: {content_type or 'unknown'}"
                )
            final_url = validate_cbe_url(getattr(response, "geturl", lambda: target)())
            body = _read_body(response, max_bytes=max_bytes)
    except CBEFetchError:
        raise
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise CBEFetchError(f"CBE fetch failed: {exc}") from exc

    try:
        text = body.decode(charset, errors="strict")
    except LookupError as exc:
        raise CBEFetchError(f"Unsupported CBE charset: {charset}") from exc
    except UnicodeDecodeError as exc:
        raise CBEFetchError("Could not decode CBE page text") from exc

    blocked = blocked_page_reason(text)
    if blocked:
        raise CBEFetchError(
            f"CBE page was blocked by a {blocked}; report the block and ask the "
            "user to supply the CBE page file or pasted text with the page link "
            "(never bypass the block)"
        )

    fetched_at = (
        now() if now is not None else datetime.now(timezone.utc)
    ).astimezone(timezone.utc)
    return {
        "url": final_url,
        "content_type": content_type,
        "text": text,
        "fetched_at": fetched_at.isoformat(timespec="seconds"),
        "source": "Central Bank of Egypt",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fetch one public CBE page on explicit user request (live, no cache)."
    )
    parser.add_argument("url", help="https://www.cbe.org.eg/... page URL")
    args = parser.parse_args(argv)
    try:
        result = fetch_cbe_page(args.url)
    except CBEFetchError as exc:
        print(f"CBE fetch error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
