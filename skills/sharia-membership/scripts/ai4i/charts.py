"""Inline SVG bar, line, and pie charts for AI For Investment reports.

Status: pytest passing; bar/line rendered in the visually checked sample PDF (2026-12-25); pie and multi-series verified by pytest (interactive browser check pending).

Charts draw only the supplied numbers and labels with neutral colors. No
external chart library, no scores, no ranking colors. Pie charts are only for
sourced part-of-whole data.
"""

from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation
from typing import Any, Iterable
from xml.sax.saxutils import escape

DEFAULT_WIDTH = 640
DEFAULT_HEIGHT = 280
SERIES_COLORS = (
    "#1f4e79",
    "#64748b",
    "#0f766e",
    "#7c3aed",
    "#b45309",
    "#0369a1",
    "#475569",
    "#6d28d9",
)


class ChartError(ValueError):
    """Raised when chart inputs cannot be drawn safely."""


def series_color(index: int) -> str:
    """Return a neutral chart color for a series or slice index."""
    return SERIES_COLORS[index % len(SERIES_COLORS)]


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


def _labels(labels: Iterable[Any]) -> list[str]:
    if isinstance(labels, (str, bytes)):
        raise ChartError("labels and values must be sequences, not strings")
    try:
        label_list = list(labels)
    except TypeError as exc:
        raise ChartError("labels and values must be sequences") from exc
    if not label_list:
        raise ChartError("labels and values must not be empty")
    return [_text(label, "label") for label in label_list]


def _values(values: Iterable[Any], count: int, name: str = "values") -> list[Decimal]:
    if isinstance(values, (str, bytes)):
        raise ChartError(f"{name} must be a sequence, not a string")
    try:
        value_list = list(values)
    except TypeError as exc:
        raise ChartError(f"{name} must be a sequence") from exc
    if not value_list:
        raise ChartError("labels and values must not be empty")
    if len(value_list) != count:
        raise ChartError("labels and values must have the same length")
    return [_number(value, "value") for value in value_list]


def _data(
    labels: Iterable[Any], values: Iterable[Any]
) -> tuple[list[str], list[Decimal]]:
    label_list = _labels(labels)
    value_list = _values(values, len(label_list))
    return label_list, value_list


def _series_data(
    labels: Iterable[Any],
    values: Iterable[Any] | None,
    series: Iterable[tuple[Any, Iterable[Any]]] | None,
) -> tuple[list[str], list[tuple[str, list[Decimal]]]]:
    label_list = _labels(labels)
    if series is not None:
        if values is not None:
            raise ChartError("use either values or series, not both")
        if isinstance(series, (str, bytes)):
            raise ChartError("series must be a sequence")
        try:
            raw_series = list(series)
        except TypeError as exc:
            raise ChartError("series must be a sequence") from exc
        if not raw_series:
            raise ChartError("series must not be empty")
        parsed: list[tuple[str, list[Decimal]]] = []
        for index, item in enumerate(raw_series):
            try:
                name, raw_values = item
            except (TypeError, ValueError) as exc:
                raise ChartError("each series needs a name and values") from exc
            parsed.append(
                (
                    _text(name, "series name"),
                    _values(raw_values, len(label_list), f"series[{index}].values"),
                )
            )
        return label_list, parsed
    if values is None:
        raise ChartError("labels and values must not be empty")
    return label_list, [("", _values(values, len(label_list)))]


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


def _point_attrs(
    label: str,
    value: Decimal,
    series_index: int,
    series_name: str,
    interactive: bool,
) -> str:
    attrs = (
        f' data-label="{_esc(label)}" data-value="{_esc(_format(value))}" '
        f'data-series="{series_index}"'
    )
    if series_name:
        attrs += f' data-series-name="{_esc(series_name)}"'
    if interactive:
        attrs += ' tabindex="0" role="img"'
    return attrs


def bar_chart_svg(
    labels: Iterable[Any],
    values: Iterable[Any] | None = None,
    *,
    title: str = "",
    unit: str = "",
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    series: Iterable[tuple[Any, Iterable[Any]]] | None = None,
    interactive: bool = False,
) -> str:
    """Return an inline SVG vertical bar chart with a zero baseline."""
    texts, series_data = _series_data(labels, values, series)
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

    all_numbers = [number for _, numbers in series_data for number in numbers]
    low = min(Decimal("0"), min(all_numbers))
    high = max(Decimal("0"), max(all_numbers))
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

    slot = plot_width / len(texts)
    series_count = len(series_data)
    group_width = max(4.0, min(56.0, slot * 0.62))
    bar_width = group_width if series_count == 1 else max(2.0, group_width / series_count * 0.86)
    for series_index, (series_name, numbers) in enumerate(series_data):
        color = series_color(series_index)
        for index, (label, value) in enumerate(zip(texts, numbers)):
            center_x = left + slot * (index + 0.5)
            if series_count > 1:
                offset = (series_index - (series_count - 1) / 2) * (group_width / series_count)
                center_x += offset
            value_y = y_of(value)
            bar_y = min(value_y, zero_y)
            bar_height = abs(value_y - zero_y)
            attrs = _point_attrs(label, value, series_index, series_name, interactive)
            parts.append(
                f'<rect x="{center_x - bar_width / 2:.2f}" y="{bar_y:.2f}" '
                f'width="{bar_width:.2f}" height="{bar_height:.2f}" '
                f'fill="{color}"{attrs}/>'
            )
            parts.append(
                f'<text x="{center_x:.2f}" y="{bar_y - 6:.2f}" font-size="11" '
                f'text-anchor="middle" fill="#0f172a" data-series="{series_index}">'
                f"{_esc(_format(value))}</text>"
            )
    for index, label in enumerate(texts):
        center_x = left + slot * (index + 0.5)
        parts.append(
            f'<text x="{center_x:.2f}" y="{safe_height - 16}" font-size="11" '
            f'text-anchor="middle" fill="#334155">{_esc(label)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def line_chart_svg(
    labels: Iterable[Any],
    values: Iterable[Any] | None = None,
    *,
    title: str = "",
    unit: str = "",
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    series: Iterable[tuple[Any, Iterable[Any]]] | None = None,
    interactive: bool = False,
) -> str:
    """Return an inline SVG line chart with one labeled point per value."""
    texts, series_data = _series_data(labels, values, series)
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

    all_numbers = [number for _, numbers in series_data for number in numbers]
    lowest = min(all_numbers)
    highest = max(all_numbers)
    if highest == lowest:
        pad = abs(highest) * Decimal("0.1") or Decimal("1")
    else:
        pad = (highest - lowest) * Decimal("0.1")
    low = lowest - pad
    high = highest + pad
    span = high - low

    def x_of(index: int) -> float:
        if len(texts) == 1:
            return left + plot_width / 2
        return left + plot_width * index / (len(texts) - 1)

    def y_of(value: Decimal) -> float:
        return top + plot_height * float((high - value) / span)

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
    anchors = (
        ["middle"]
        if len(texts) == 1
        else ["start"] + ["middle"] * (len(texts) - 2) + ["end"]
    )
    for series_index, (series_name, numbers) in enumerate(series_data):
        color = series_color(series_index)
        points = [
            (x_of(index), y_of(value)) for index, value in enumerate(numbers)
        ]
        polyline = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        parts.append(
            f'<polyline points="{polyline}" fill="none" stroke="{color}" '
            f'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" '
            f'data-series="{series_index}"/>'
        )
        for index, (label, value) in enumerate(zip(texts, numbers)):
            x, y = points[index]
            attrs = _point_attrs(label, value, series_index, series_name, interactive)
            parts.append(
                f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" fill="{color}" '
                f'data-series="{series_index}"/>'
            )
            if interactive:
                parts.append(
                    f'<circle class="chart-hit" cx="{x:.2f}" cy="{y:.2f}" r="12" '
                    f'fill="transparent" stroke="transparent"{attrs}/>'
                )
            parts.append(
                f'<text x="{x:.2f}" y="{y - 8:.2f}" font-size="10" '
                f'text-anchor="middle" fill="#0f172a" data-series="{series_index}">'
                f"{_esc(_format(value))}</text>"
            )
    for index, label in enumerate(texts):
        parts.append(
            f'<text x="{x_of(index):.2f}" y="{safe_height - 16}" font-size="11" '
            f'text-anchor="{anchors[index]}" fill="#334155">{_esc(label)}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)


def pie_chart_svg(
    labels: Iterable[Any],
    values: Iterable[Any],
    *,
    title: str = "",
    unit: str = "",
    width: int = DEFAULT_WIDTH,
    height: int = 320,
    interactive: bool = False,
) -> str:
    """Return an inline SVG pie chart for positive part-of-whole values."""
    texts, numbers = _data(labels, values)
    if len(numbers) < 2:
        raise ChartError("pie charts need at least two parts")
    if any(number <= 0 for number in numbers):
        raise ChartError("pie chart values must be positive")
    safe_width = _size(width, "width", 240)
    safe_height = _size(height, "height", 200)
    title_text = _text(title, "title") if title else ""
    if not isinstance(unit, str):
        raise ChartError("unit must be a string")
    unit_text = unit.strip()
    heading = _heading(title_text, unit_text)
    total = sum(numbers, Decimal("0"))
    if total <= 0:
        raise ChartError("pie chart total must be positive")

    parts = _open_svg(safe_width, safe_height, heading or "pie chart")
    if heading:
        parts.append(
            f'<text x="16" y="26" font-size="14" font-weight="bold" '
            f'fill="#0f172a">{_esc(heading)}</text>'
        )
    radius = min(safe_width * 0.22, (safe_height - 50) * 0.42)
    center_x = safe_width / 2
    center_y = 32 + (safe_height - 32) / 2
    angle = -math.pi / 2
    for index, (label, value) in enumerate(zip(texts, numbers)):
        fraction = float(value / total)
        sweep = fraction * 2 * math.pi
        start_angle = angle
        end_angle = angle + sweep
        angle = end_angle
        x1 = center_x + radius * math.cos(start_angle)
        y1 = center_y + radius * math.sin(start_angle)
        x2 = center_x + radius * math.cos(end_angle)
        y2 = center_y + radius * math.sin(end_angle)
        large_arc = 1 if sweep > math.pi else 0
        path = (
            f"M {center_x:.2f} {center_y:.2f} L {x1:.2f} {y1:.2f} "
            f"A {radius:.2f} {radius:.2f} 0 {large_arc} 1 {x2:.2f} {y2:.2f} Z"
        )
        attrs = _point_attrs(label, value, index, "", interactive)
        parts.append(
            f'<path d="{path}" fill="{series_color(index)}" stroke="#ffffff" '
            f'stroke-width="1.5"{attrs}/>'
        )
        if fraction >= 0.07:
            mid = start_angle + sweep / 2
            tx = center_x + radius * 0.62 * math.cos(mid)
            ty = center_y + radius * 0.62 * math.sin(mid)
            parts.append(
                f'<text x="{tx:.2f}" y="{ty + 4:.2f}" font-size="11" '
                f'text-anchor="middle" fill="#ffffff" data-series="{index}">'
                f"{_esc(_format(value))}</text>"
            )
    parts.append("</svg>")
    return "".join(parts)
