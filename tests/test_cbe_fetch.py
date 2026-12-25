"""Unit tests for the conditional CBE fetcher using fake openers only.

Status: pytest passing with fake openers only (2026-12-25).

No test in this file touches the network. Every response is a local fake.
"""

from __future__ import annotations

from datetime import datetime, timezone
from urllib.error import URLError

import pytest

from cbe_fetch import (
    CBEFetchError,
    _SafeRedirectHandler,
    fetch_cbe_page,
    is_enabled,
    validate_cbe_url,
)

ROBOTS_URL = "https://www.cbe.org.eg/robots.txt"
PAGE_URL = "https://www.cbe.org.eg/en/economic-research/statistics"
ALLOW_ROBOTS = b"User-agent: *\nAllow: /\n"
FIXED_NOW = datetime(2026, 12, 23, 10, 30, 45, tzinfo=timezone.utc)


class FakeResponse:
    def __init__(
        self,
        body: bytes = b"",
        status: int = 200,
        content_type: str | None = "text/html; charset=utf-8",
        url: str = PAGE_URL,
    ) -> None:
        self._body = body
        self.status = status
        self.headers = {"Content-Type": content_type} if content_type is not None else {}
        self._url = url

    def read(self, amount: int = -1) -> bytes:
        if amount is None or amount < 0:
            return self._body
        return self._body[:amount]

    def geturl(self) -> str:
        return self._url

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc_info) -> bool:
        return False


def robots_response() -> FakeResponse:
    return FakeResponse(ALLOW_ROBOTS, content_type="text/plain", url=ROBOTS_URL)


def page_response(text: str = "<html>التضخم 12.5%</html>") -> FakeResponse:
    return FakeResponse(text.encode("utf-8"), url=PAGE_URL)


def make_opener(robots=None, page=None):
    robots_reply = robots if robots is not None else robots_response()
    page_reply = page if page is not None else page_response()
    calls: list[str] = []

    def opener(url: str, timeout: float):
        calls.append(url)
        reply = robots_reply if url == ROBOTS_URL else page_reply
        if isinstance(reply, BaseException):
            raise reply
        return reply

    return opener, calls


@pytest.mark.parametrize("value", ["0", "false", "FALSE", " off ", "no", "No"])
def test_is_enabled_false_for_off_values(value):
    assert is_enabled({"AI4I_CBE_FETCH": value}) is False


def test_is_enabled_true_by_default_and_for_other_values():
    assert is_enabled({}) is True
    assert is_enabled({"AI4I_CBE_FETCH": "1"}) is True
    assert is_enabled({"AI4I_CBE_FETCH": "yes"}) is True


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (PAGE_URL, PAGE_URL),
        (
            "https://cbe.org.eg/en/page?page=1#top",
            "https://cbe.org.eg/en/page?page=1#top",
        ),
        ("https://www.cbe.org.eg/", "https://www.cbe.org.eg/"),
        ("https://www.cbe.org.eg:443/en/page", "https://www.cbe.org.eg:443/en/page"),
        ("  https://www.cbe.org.eg/en/page  ", "https://www.cbe.org.eg/en/page"),
    ],
)
def test_validate_cbe_url_accepts_public_https_cbe_pages(url, expected):
    assert validate_cbe_url(url) == expected


@pytest.mark.parametrize(
    ("url", "message"),
    [
        ("", "CBE URL is required"),
        (None, "CBE URL is required"),
        ("http://www.cbe.org.eg/en/page", "https URLs only"),
        ("https://example.com/en/page", "cbe.org.eg hosts only"),
        ("https://www.cbe.org.eg.evil.example/en/page", "cbe.org.eg hosts only"),
        ("https://user:secret@www.cbe.org.eg/en/page", "must not contain credentials"),
        ("https://www.cbe.org.eg:8443/en/page", "default https port only"),
        ("https://www.cbe.org.eg:abc/en/page", "invalid port"),
        ("https://www.cbe.org.eg/sitecore/content/home", "sitecore"),
        ("https://www.cbe.org.eg/SiteCore/content/home", "sitecore"),
        ("https://www.cbe.org.eg/en/sitecore/content", "sitecore"),
        ("https://www.cbe.org.eg/en%2fsitecore/content", "sitecore"),
        ("https://www.cbe.org.eg/%73itecore/content", "sitecore"),
        ("https://www.cbe.org.eg/en/page with space", "must not contain whitespace"),
    ],
)
def test_validate_cbe_url_rejects_unsafe_urls(url, message):
    with pytest.raises(CBEFetchError) as excinfo:
        validate_cbe_url(url)
    assert message in str(excinfo.value)


def test_fetch_rejects_non_cbe_url_before_any_network_call():
    opener, calls = make_opener()
    with pytest.raises(CBEFetchError):
        fetch_cbe_page(
            "https://example.com/page",
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert calls == []


def test_fetch_disabled_by_env_makes_no_network_call():
    opener, calls = make_opener()
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            environ={"AI4I_CBE_FETCH": "0"},
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "disabled" in str(excinfo.value)
    assert calls == []


def test_fetch_success_checks_robots_pauses_then_reads_page():
    events = []

    def opener(url: str, timeout: float):
        events.append(("fetch", url))
        if url == ROBOTS_URL:
            return robots_response()
        return FakeResponse(
            "<html>التضخم 12.5%</html>".encode("utf-8"),
            content_type="text/html; charset=utf-8",
            url=PAGE_URL,
        )

    def sleep(seconds: float) -> None:
        events.append(("sleep", seconds))

    result = fetch_cbe_page(
        PAGE_URL,
        opener=opener,
        sleep=sleep,
        now=lambda: FIXED_NOW,
        pause_seconds=0.5,
    )

    assert events == [
        ("fetch", ROBOTS_URL),
        ("sleep", 0.5),
        ("fetch", PAGE_URL),
    ]
    assert result == {
        "url": PAGE_URL,
        "content_type": "text/html",
        "text": "<html>التضخم 12.5%</html>",
        "fetched_at": "2026-12-23T10:30:45+00:00",
        "source": "Central Bank of Egypt",
    }


def test_fetch_with_zero_pause_does_not_sleep():
    slept: list[float] = []
    opener, calls = make_opener()
    result = fetch_cbe_page(
        PAGE_URL,
        opener=opener,
        sleep=slept.append,
        now=lambda: FIXED_NOW,
        pause_seconds=0,
    )
    assert slept == []
    assert calls == [ROBOTS_URL, PAGE_URL]
    assert result["source"] == "Central Bank of Egypt"


def test_fetch_decodes_declared_charset_and_allows_plain_text():
    text = "نص عربي"
    page = FakeResponse(
        text.encode("windows-1256"),
        content_type="text/plain; charset=windows-1256",
        url=PAGE_URL,
    )
    opener, calls = make_opener(page=page)
    result = fetch_cbe_page(
        PAGE_URL,
        opener=opener,
        sleep=lambda seconds: None,
        now=lambda: FIXED_NOW,
        pause_seconds=0,
    )
    assert result["content_type"] == "text/plain"
    assert result["text"] == text
    assert calls == [ROBOTS_URL, PAGE_URL]


def test_fetch_refuses_when_robots_disallows_and_skips_page():
    slept: list[float] = []
    robots = FakeResponse(
        b"User-agent: *\nDisallow: /en/\n",
        content_type="text/plain",
        url=ROBOTS_URL,
    )
    opener, calls = make_opener(robots=robots)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=slept.append,
            now=lambda: FIXED_NOW,
            pause_seconds=0.5,
        )
    assert "robots.txt disallows this URL" in str(excinfo.value)
    assert calls == [ROBOTS_URL]
    assert slept == []


def test_fetch_refuses_when_robots_returns_error_status():
    robots = FakeResponse(b"", status=503, content_type="text/plain", url=ROBOTS_URL)
    opener, calls = make_opener(robots=robots)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "robots.txt returned status 503" in str(excinfo.value)
    assert calls == [ROBOTS_URL]


def test_fetch_refuses_when_robots_cannot_be_read():
    opener, calls = make_opener(robots=URLError("dns failure"))
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "Could not read CBE robots.txt" in str(excinfo.value)
    assert calls == [ROBOTS_URL]


@pytest.mark.parametrize(
    ("page", "message"),
    [
        (URLError("offline"), "CBE fetch failed"),
        (TimeoutError("timed out"), "CBE fetch failed"),
        (FakeResponse(b"", status=404, url=PAGE_URL), "returned status 404"),
        (FakeResponse(b"", status=500, url=PAGE_URL), "returned status 500"),
    ],
)
def test_fetch_refuses_failed_page_responses(page, message):
    opener, _ = make_opener(page=page)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert message in str(excinfo.value)


@pytest.mark.parametrize(
    ("content_type", "message"),
    [
        ("application/pdf", "Unsupported CBE content type: application/pdf"),
        ("application/json; charset=utf-8", "Unsupported CBE content type: application/json"),
        (None, "Unsupported CBE content type: unknown"),
    ],
)
def test_fetch_rejects_unsupported_content_types(content_type, message):
    page = FakeResponse(b"%PDF", content_type=content_type, url=PAGE_URL)
    opener, _ = make_opener(page=page)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert message in str(excinfo.value)


def test_fetch_rejects_disallowed_final_url():
    page = FakeResponse(
        b"<html></html>",
        url="https://www.cbe.org.eg.evil.example/page",
    )
    opener, _ = make_opener(page=page)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "cbe.org.eg hosts only" in str(excinfo.value)


def test_fetch_rejects_body_over_limit_and_accepts_body_at_limit():
    big = FakeResponse(
        b"a" * 51,
        content_type="text/plain; charset=utf-8",
        url=PAGE_URL,
    )
    opener, _ = make_opener(page=big)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
            max_bytes=50,
        )
    assert "larger than the allowed limit" in str(excinfo.value)

    exact = FakeResponse(
        b"a" * 50,
        content_type="text/plain; charset=utf-8",
        url=PAGE_URL,
    )
    opener, _ = make_opener(page=exact)
    result = fetch_cbe_page(
        PAGE_URL,
        opener=opener,
        sleep=lambda seconds: None,
        now=lambda: FIXED_NOW,
        pause_seconds=0,
        max_bytes=50,
    )
    assert result["text"] == "a" * 50


def test_fetch_rejects_unknown_charset_and_undecodable_bytes():
    bad_charset = FakeResponse(
        b"abc",
        content_type="text/html; charset=no-such-charset",
        url=PAGE_URL,
    )
    opener, _ = make_opener(page=bad_charset)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "Unsupported CBE charset" in str(excinfo.value)

    bad_bytes = FakeResponse(
        b"\xff\xfe\x00",
        content_type="text/html; charset=utf-8",
        url=PAGE_URL,
    )
    opener, _ = make_opener(page=bad_bytes)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "Could not decode CBE page text" in str(excinfo.value)


BLOCKED_PAGE_BODY = (
    b"<html><head><title>Request Rejected</title></head>\n"
    b"<body>The requested URL was rejected. Please consult with your administrator."
    b"<br/><br/>\nYour support ID is 6c6d95ec-e0f7-4625-acae-58e9d1fb036e<br/><br/>"
    b"<a href='javascript:history.back();'>[Go Back]</a></body></html>\n"
)


def test_fetch_treats_request_rejected_waf_page_as_blocked_without_retry():
    page = FakeResponse(BLOCKED_PAGE_BODY, status=200, url=PAGE_URL)
    opener, calls = make_opener(page=page)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    message = str(excinfo.value)
    assert "blocked by a Request Rejected WAF page" in message
    assert "6c6d95ec-e0f7-4625-acae-58e9d1fb036e" in message
    assert "pasted text" in message and "page link" in message
    assert calls == [ROBOTS_URL, PAGE_URL]


def test_fetch_treats_blocked_robots_page_as_blocked():
    robots = FakeResponse(
        BLOCKED_PAGE_BODY, content_type="text/html", url=ROBOTS_URL
    )
    opener, calls = make_opener(robots=robots)
    with pytest.raises(CBEFetchError) as excinfo:
        fetch_cbe_page(
            PAGE_URL,
            opener=opener,
            sleep=lambda seconds: None,
            pause_seconds=0,
        )
    assert "robots.txt returned a Request Rejected WAF page" in str(excinfo.value)
    assert calls == [ROBOTS_URL]


def test_redirect_handler_blocks_non_cbe_and_sitecore_targets():
    handler = _SafeRedirectHandler()
    with pytest.raises(CBEFetchError):
        handler.redirect_request(
            None, None, 302, "Found", {}, "https://evil.example/page"
        )
    with pytest.raises(CBEFetchError):
        handler.redirect_request(
            None,
            None,
            302,
            "Found",
            {},
            "https://www.cbe.org.eg/sitecore/content",
        )
