"""Extraction of proposed numbers from user-supplied files and pasted text.

Status: written, not tested (2026-12-23).

Nothing extracted here is usable until the user confirms it. Unreadable text
stays empty (value None) and can never be confirmed as a number.
"""

from __future__ import annotations

import csv
import io
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable


class ExtractionError(ValueError):
    """Raised when input layout cannot be parsed safely."""


_TRANSLATION = str.maketrans(
    {
        "٠": "0",
        "١": "1",
        "٢": "2",
        "٣": "3",
        "٤": "4",
        "٥": "5",
        "٦": "6",
        "٧": "7",
        "٨": "8",
        "٩": "9",
        "۰": "0",
        "۱": "1",
        "۲": "2",
        "۳": "3",
        "۴": "4",
        "۵": "5",
        "۶": "6",
        "۷": "7",
        "۸": "8",
        "۹": "9",
        "٫": ".",
        "٬": ",",
    }
)

_STRICT_NUMBER_RE = re.compile(r"^[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")
_PREFIX_NUMBER_RE = re.compile(
    r"^\s*(\(?\s*[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*\)?\s*[%٪]?)"
)


def normalize_digits(text: str) -> str:
    """Convert Arabic-Indic digits and separators to ASCII forms."""
    return text.translate(_TRANSLATION)


def parse_number(raw: Any) -> Decimal | None:
    """Parse one unambiguous number; return None instead of guessing."""
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, Decimal):
        return raw if raw.is_finite() else None
    if isinstance(raw, (int, float)):
        try:
            number = Decimal(str(raw))
        except InvalidOperation:
            return None
        return number if number.is_finite() else None
    if not isinstance(raw, str):
        return None

    text = normalize_digits(raw).strip()
    text = re.sub(r"\s+([%٪])$", r"\1", text)
    if not text:
        return None

    negative = False
    if text.startswith("(") or text.endswith(")"):
        if not (text.startswith("(") and text.endswith(")")):
            return None
        negative = True
        text = text[1:-1].strip()

    if text.endswith("%") or text.endswith("٪"):
        text = text[:-1].strip()
    if not text:
        return None

    if negative:
        if text[0] in "+-":
            return None
        text = "-" + text

    if not _STRICT_NUMBER_RE.fullmatch(text):
        return None
    try:
        number = Decimal(text.replace(",", ""))
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def split_value_unit(
    raw: Any, default_unit: str = ""
) -> tuple[Decimal | None, str, str]:
    """Return (value, unit, raw_text) for text that may start with a number."""
    raw_text = "" if raw is None else str(raw).strip()
    normalized = normalize_digits(raw_text)
    match = _PREFIX_NUMBER_RE.match(normalized)
    if not match:
        return None, default_unit.strip(), raw_text

    token = match.group(1).strip()
    rest = normalized[match.end() :].strip()

    had_percent = token.endswith(("%", "٪")) or rest.startswith(("%", "٪"))
    if rest.startswith(("%", "٪")):
        rest = rest[1:].strip()

    if rest:
        first_unit_token = rest.split()[0]
        if (
            rest[0].isdigit()
            or rest[0] in ".,٬،"
            or rest.startswith(("+", "-"))
            or first_unit_token[:1].isdigit()
        ):
            return None, default_unit.strip(), raw_text

    value = parse_number(token)
    if value is None:
        return None, default_unit.strip(), raw_text
    if had_percent:
        unit = "percent"
    else:
        unit = rest or default_unit.strip()
    return value, unit, raw_text


def _make_item(label: str, raw_value: Any, unit: str, default_unit: str) -> dict[str, Any]:
    value, parsed_unit, raw_text = split_value_unit(raw_value, default_unit=default_unit)
    explicit_unit = unit.strip()
    if parsed_unit == "percent":
        final_unit = "percent"
    elif explicit_unit:
        final_unit = explicit_unit
    else:
        final_unit = parsed_unit
    return {
        "label": label.strip(),
        "raw_value": raw_text,
        "value": value,
        "unit": final_unit,
        "status": "proposed" if value is not None else "unreadable",
        "confirmed": False,
    }


def read_text_file(path: str | Path) -> str:
    """Read a UTF-8 text file, stripping a BOM if present."""
    return Path(path).read_text(encoding="utf-8-sig")


def extract_kv_lines(text: str, default_unit: str = "") -> list[dict[str, Any]]:
    """Extract proposed items from 'label: value' lines, skipping # comments."""
    items: list[dict[str, Any]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" in stripped:
            label, raw_value = stripped.split(":", 1)
        elif "：" in stripped:
            label, raw_value = stripped.split("：", 1)
        else:
            continue
        if not label.strip() or not raw_value.strip():
            continue
        items.append(_make_item(label, raw_value, "", default_unit))
    return items


def extract_csv(
    text: str,
    *,
    label_column: str,
    value_columns: Iterable[str],
    default_unit: str = "",
    unit_map: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Extract proposed items from CSV text using explicit column names."""
    columns = list(value_columns)
    if not label_column or not columns:
        raise ExtractionError("label_column and at least one value column are required")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ExtractionError("CSV is empty")
    missing = [name for name in [label_column, *columns] if name not in reader.fieldnames]
    if missing:
        raise ExtractionError("CSV missing columns: " + ", ".join(missing))
    units = unit_map or {}
    items: list[dict[str, Any]] = []
    for row in reader:
        base = (row.get(label_column) or "").strip()
        if not base:
            continue
        for column in columns:
            raw_value = (row.get(column) or "").strip()
            label = base if len(columns) == 1 else f"{base} ({column})"
            items.append(
                _make_item(label, raw_value, units.get(column, ""), default_unit)
            )
    return items


def propose_rows(rows: Iterable[Any], default_unit: str = "") -> list[dict[str, Any]]:
    """Normalize raw rows (for example from a screenshot or PDF) into proposals."""
    items: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ExtractionError(f"rows[{index}] must be an object")
        label = str(row.get("label") or "").strip()
        if not label:
            raise ExtractionError(f"rows[{index}].label is required")
        raw_value = row.get("raw_value")
        unit = str(row.get("unit") or "")
        items.append(_make_item(label, raw_value, unit, default_unit))
    return items


def confirm(
    items: Iterable[dict[str, Any]], accepted_indexes: Iterable[int]
) -> list[dict[str, Any]]:
    """Return copies where accepted numeric proposals become confirmed."""
    result = [dict(item) for item in items]
    accepted = set(accepted_indexes)
    for index in accepted:
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or not 0 <= index < len(result)
        ):
            raise ExtractionError(f"invalid item index: {index!r}")
    for index, item in enumerate(result):
        if (
            index in accepted
            and item.get("status") == "proposed"
            and item.get("value") is not None
        ):
            item["confirmed"] = True
            item["status"] = "confirmed"
    return result


def confirmed_only(items: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return only items the user confirmed and that hold a numeric value."""
    return [
        dict(item)
        for item in items
        if item.get("confirmed") is True
        and item.get("status") == "confirmed"
        and item.get("value") is not None
    ]
