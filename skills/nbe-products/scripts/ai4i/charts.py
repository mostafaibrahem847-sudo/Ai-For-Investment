"""Inline SVG bar and line charts for AI For Investment reports.

Status: pytest passing and rendered in the visually checked sample PDF (2026-12-25).

Charts draw only the supplied numbers and labels with neutral colors. No
external chart library, no scores, no ranking colors.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Iterable
from xml.sax.saxutils import escape

DEFAULT_WIDTH = 640
DEFAULT_HEIGHT = 280


class ChartError(ValueError):
    """Raised when chart inputs cannot be drawn safely."""


def _text(value: Any, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ChartError(f"{name} must be a non-empty string")
    return value.strip()


def _number(value: Any, name: str) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise ChartError(f"{name} must be a finite number")
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, (int, float)):
        try:
            number = Decimal(str(value))
        except InvalidOperation as exc:
            raise ChartError(f"{name} must be a finite number") from exc
    else:
        raise ChartError(f"{name} must be a finite number")
    if not number.is_finite():
        raise ChartError(f"{name} must be a finite number")
    return number


def _data(
    labels: Iterable[Any], values: Iterable[Any]
) -> tuple[list[str], list[Decimal]]:
    if isinstance(labels, (str, bytes)) or isinstance(values, (str, bytes)):
        raise ChartError("labels and values must be sequences, not strings")
    try:
        label_list = list(labels)
        value_list = list(values)
    except TypeError as exc:
        raise ChartError("labels and values must be sequences") from exc
    if not label_list or not value_list:
        raise ChartError("labels and values must not be empty")
    if len(label_list) != len(value_list):
        raise ChartError("labels and values must have the same length")
    return (
        [_text(label, "label") for label in label_list],
        [_number(value, "value") for value in value_list],
    )


def _size(value: Any, name: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ChartError(f"{name} must be an integer of at least {minimum}")
    return value


def _esc(text: str) -> str:
    return escape(text, {'"': "&quot;"})


def _format(value: Decimal) -> str:
    text = format(value, ",f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in {"", "-0"} else text


def _heading(title: str, unit: str) -> str:
    if not title:
        return ""
    return f"{title} ({unit})" if unit else title


def _open_svg(width: int, height: int, aria: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="chart" '
        f'viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" dir="ltr">',
        f"<title>{_esc(aria)}</title>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]


def _base_geometry(
    width: int, height: int, heading: str
) -> tuple[int, int, int, int, int, int]:
    top = 46 if heading else 18
    left = 58
    right = 22
    bottom = 46
    plot_width = width - left - right
    plot_height = height - top - bottom
    if plot_width < 40 or plot_height < 40:
        raise ChartError("width or height is too small for the chart")
    return left, top, plot_width, plot_height, right, bottom


def bar_chart_svg(
    labels: Iterable[Any],
    values: Iterable[Any],
    *,
    title: str = "",
    unit: str = "",
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
) -> str:
    """Return an inline SVG vertical bar chart with a zero baseline."""
    texts, numbers = _data(labels, values)
    safe_width = _size(width, "width", 240)
    safe_height = _size(height, "height", 160)
    title_text = _text(title, "title") if title else ""
    if not isinstance(unit, str):
        raise ChartError("unit must be a string")
    unit_text = unit.strip()
    heading = _heading(title_text, unit_text)
    left, top, plot_width, plot_height, _, _ = _base_geometry(
        safe_width, safe_height, heading
    )

    low = min(Decimal("0"), min(numbers))
    high = max(Decimal("0"), max(numbers))
    if high == low:
        high = low + Decimal("1")
    span = high - low

    def y_of(value: Decimal) -> float:
        return top + plot_height * float((high - value) / span)

    zero_y = y_of(Decimal("0"))
    parts = _open_svg(safe_width, safe_height, heading or "bar chart")
    if heading:
        parts.append(
            f'<text x="16" y="26" font-size="14" font-weight="bold" '
            f'fill="#0f172a">{_esc(heading)}</text>'
        )
    parts.append(
        f'<line x1="{left}" y1="{zero_y:.2f}" x2="{left + plot_width}" '
        f'y2="{zero_y:.2f}" stroke="#94a3b8" stroke-width="1"/>'
    )

    slot = plot_width / len(numbers)
    bar_width = max(4.0, min(56.0, slot * 0.62))
    for index, (label, value) in enumerate(zip(texts, numbers)):
        center_x = left + slot * (index + 0.5)
        value_y = y_of(value)
        bar_y = min(value_y, zero_y)
        bar_height = abs(value_y - zero_y)
        parts.append(
            f'<rect x="{center_x - bar_width / 2:.2f}" y="{bar_y:.2f}" '
            f'width="{bar_width:.2f}" height="{bar_height:.2f}" fill="#1f4e79"/>'
        )
        parts.append(
            f'<text x="{center_x:.2f}" y="{bar_y - 6:.2f}" font-size="11" '
            f'text-anchor="middle" fill="#0f172a">{_esc(_format(value))}</text>'
        )
        parts.append(
            f'<text x="{center_x:.2f}" y="{safe_height - 16}" font-size="11" '
            f'text-anchor="middle" fill="#334155">{_esc(label)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def line_chart_svg(
    labels: Iterable[Any],
    values: Iterable[Any],
    *,
    title: str = "",
    unit: str = "",
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
) -> str:
    """Return an inline SVG line chart with one labeled point per value."""
    texts, numbers = _data(labels, values)
    safe_width = _size(width, "width", 240)
    safe_height = _size(height, "height", 160)
    title_text = _text(title, "title") if title else ""
    if not isinstance(unit, str):
        raise ChartError("unit must be a string")
    unit_text = unit.strip()
    heading = _heading(title_text, unit_text)
    left, top, plot_width, plot_height, _, _ = _base_geometry(
        safe_width, safe_height, heading
    )

    lowest = min(numbers)
    highest = max(numbers)
    if highest == lowest:
        pad = abs(highest) * Decimal("0.1") or Decimal("1")
    else:
        pad = (highest - lowest) * Decimal("0.1")
    low = lowest - pad
    high = highest + pad
    span = high - low

    def x_of(index: int) -> float:
        if len(numbers) == 1:
            return left + plot_width / 2
        return left + plot_width * index / (len(numbers) - 1)

    def y_of(value: Decimal) -> float:
        return top + plot_height * float((high - value) / span)

    points = [
        (x_of(index), y_of(value)) for index, value in enumerate(numbers)
    ]
    parts = _open_svg(safe_width, safe_height, heading or "line chart")
    if heading:
        parts.append(
            f'<text x="16" y="26" font-size="14" font-weight="bold" '
            f'fill="#0f172a">{_esc(heading)}</text>'
        )
    parts.append(
        f'<line x1="{left}" y1="{top + plot_height}" x2="{left + plot_width}" '
        f'y2="{top + plot_height}" stroke="#94a3b8" stroke-width="1"/>'
    )
    parts.append(
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}" '
        f'stroke="#94a3b8" stroke-width="1"/>'
    )
    polyline = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    parts.append(
        f'<polyline points="{polyline}" fill="none" stroke="#1f4e79" '
        f'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
    )
    anchors = (
        ["middle"]
        if len(texts) == 1
        else ["start"] + ["middle"] * (len(texts) - 2) + ["end"]
    )
    for index, (label, value) in enumerate(zip(texts, numbers)):
        x, y = points[index]
        parts.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" fill="#1f4e79"/>'
        )
        parts.append(
            f'<text x="{x:.2f}" y="{y - 8:.2f}" font-size="10" '
            f'text-anchor="middle" fill="#0f172a">{_esc(_format(value))}</text>'
        )
        parts.append(
            f'<text x="{x:.2f}" y="{safe_height - 16}" font-size="11" '
            f'text-anchor="{anchors[index]}" fill="#334155">{_esc(label)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)
