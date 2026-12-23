"""Validation of sources and sourced figures for AI For Investment reports.

Status: written, not tested (2026-12-23).

Rules enforced here:
- every reported number has a source, link, and date;
- missing values stay empty and carry a reason;
- old values carry a note;
- conflicting values are shown together (at least two entries).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from datetime import date
from decimal import Decimal
from typing import Any, Iterable
from urllib.parse import urlsplit

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

VALID_STATUSES = ("ok", "old", "conflict", "missing")
GAP_STATUSES = ("old", "conflict", "missing")


class ValidationError(ValueError):
    """Raised when report data breaks a data rule."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_iso_date(value: Any) -> bool:
    """Return True only for a real YYYY-MM-DD calendar date."""
    if not isinstance(value, str) or not _ISO_DATE_RE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def is_http_url(value: Any) -> bool:
    """Return True for a plain http(s) URL with a dotted host and no spaces."""
    if not isinstance(value, str) or not value or value != value.strip():
        return False
    if any(ch.isspace() for ch in value):
        return False
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"}:
        return False
    host = parsed.hostname or ""
    return bool(parsed.netloc) and "." in host


def is_number(value: Any) -> bool:
    """Numeric values accepted in report data (bools and strings rejected)."""
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, Decimal):
        return value.is_finite()
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    return False


def validate_sources(sources: Any) -> list[str]:
    """Return a list of problems with a report's source table."""
    errors: list[str] = []
    if not isinstance(sources, list):
        return ["sources must be a list"]
    seen: set[str] = set()
    for index, source in enumerate(sources):
        where = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{where} must be an object")
            continue
        source_id = source.get("id")
        if not _non_empty_str(source_id):
            errors.append(f"{where}.id is required")
        elif source_id in seen:
            errors.append(f"{where}.id duplicates '{source_id}'")
        else:
            seen.add(source_id)
        if not _non_empty_str(source.get("title")):
            errors.append(f"{where}.title is required")
        if not is_http_url(source.get("url")):
            errors.append(f"{where}.url must be a full http(s) link")
        if not is_iso_date(source.get("accessed")):
            errors.append(f"{where}.accessed must be a YYYY-MM-DD date")
    return errors


def validate_figures(figures: Any, sources: Any) -> list[str]:
    """Return problems with figure records against a source table."""
    errors: list[str] = []
    if not isinstance(figures, list):
        return ["figures must be a list"]

    source_ids: set[str] = set()
    if isinstance(sources, list):
        for source in sources:
            if isinstance(source, dict) and _non_empty_str(source.get("id")):
                source_ids.add(source["id"])

    conflict_labels: Counter[str] = Counter()
    for index, figure in enumerate(figures):
        where = f"figures[{index}]"
        if not isinstance(figure, dict):
            errors.append(f"{where} must be an object")
            continue

        label = figure.get("label")
        if not _non_empty_str(label):
            errors.append(f"{where}.label is required")
        if not _non_empty_str(figure.get("unit")):
            errors.append(f"{where}.unit is required")

        status = figure.get("status")
        if status not in VALID_STATUSES:
            errors.append(f"{where}.status must be one of {VALID_STATUSES}")
            continue

        if not is_iso_date(figure.get("as_of")):
            errors.append(f"{where}.as_of must be a YYYY-MM-DD date")

        value = figure.get("value")
        source_id = figure.get("source_id")

        if status == "missing":
            if value is not None:
                errors.append(f"{where} is missing and must keep value empty")
            if source_id is not None:
                if not _non_empty_str(source_id):
                    errors.append(f"{where}.source_id must be empty or a source id")
                elif source_id not in source_ids:
                    errors.append(f"{where}.source_id '{source_id}' is not in sources")
            if not _non_empty_str(figure.get("reason")):
                errors.append(f"{where}.reason is required for missing data")
            continue

        if not is_number(value):
            errors.append(f"{where}.value must be a finite number")
        if not _non_empty_str(source_id):
            errors.append(f"{where}.source_id is required")
        elif source_id not in source_ids:
            errors.append(f"{where}.source_id '{source_id}' is not in sources")
        if status == "old" and not _non_empty_str(figure.get("note")):
            errors.append(f"{where}.note is required for old data")
        if status == "conflict" and _non_empty_str(label):
            conflict_labels[label] += 1

    for label, count in conflict_labels.items():
        if count < 2:
            errors.append(f"conflict figure '{label}' must show at least two values")
    return errors


def validate_report(payload: Any) -> None:
    """Raise ValidationError if a report payload breaks a data rule."""
    if not isinstance(payload, dict):
        raise ValidationError(["report must be an object"])
    errors = validate_sources(payload.get("sources"))
    errors.extend(validate_figures(payload.get("figures"), payload.get("sources")))
    if errors:
        raise ValidationError(errors)


def data_gaps(figures: Iterable[Any]) -> list[dict[str, Any]]:
    """Return the entries that must appear in the report's data gaps section."""
    gaps: list[dict[str, Any]] = []
    for figure in figures:
        if isinstance(figure, dict) and figure.get("status") in GAP_STATUSES:
            gaps.append(
                {
                    "label": figure.get("label"),
                    "status": figure.get("status"),
                    "value": figure.get("value"),
                    "source_id": figure.get("source_id"),
                    "as_of": figure.get("as_of"),
                    "reason": figure.get("reason") or figure.get("note") or "",
                }
            )
    return gaps
