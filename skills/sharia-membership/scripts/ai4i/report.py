"""Validate report JSON, render the Arabic HTML report, and convert to PDF.

Status: pytest passing; PDF rendered with installed Microsoft Edge and Noto Naskh Arabic, visually checked (2026-12-25).

report.py owns the report-level contract on top of validate.py and charts.py:
- required fields: title, as_of, summary, figures, sources, risks;
- optional fields: sections, charts, diagrams, terms;
- all dynamic text is HTML-escaped;
- the short Arabic disclaimer opens and closes every rendered report;
- render_html is the static PDF document; render_interactive_html is the
  self-contained offline interactive page with inline CSS, JS, SVG, and fonts;
- PDF conversion uses Playwright to drive an installed Chrome or Edge first, and
  only falls back to Playwright Chromium when no installed browser is found.
  Ask the user before downloading Chromium.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import sys
from decimal import Decimal, InvalidOperation
from html import escape
from pathlib import Path
from string import Template
from typing import Any

from ai4i import charts
from ai4i.validate import (
    ValidationError,
    data_gaps,
    is_http_url,
    is_iso_date,
    is_number,
    validate_figures,
    validate_sources,
)

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"
REFERENCES_DIR = Path(__file__).resolve().parents[2] / "references"

STATUS_LABELS = {
    "ok": "متاح",
    "old": "قديم",
    "conflict": "تعارض",
    "missing": "ناقص",
}
CONFLICT_REASON = "فيه أكتر من قيمة متعارضة لنفس البند."
PIE_ADVICE_MARKERS = (
    "توزيع مقترح",
    "توزيع استثماري مقترح",
    "محفظة مقترحة",
    "اقتراح توزيع",
    "توصية توزيع",
    "recommended allocation",
    "suggested allocation",
    "recommended portfolio",
    "suggested portfolio",
    "allocation suggestion",
    "portfolio allocation",
)
PIE_ADVICE_RE = re.compile(r"(توزيع|محفظة)[^،.؛\n]{0,30}(مقترح|توصي)")


class ReportRenderError(RuntimeError):
    """Raised when PDF conversion cannot run (missing Playwright or Chromium)."""


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_string_list(value: Any, where: str, *, required: bool) -> list[str]:
    if value is None and not required:
        return []
    if not isinstance(value, list):
        suffix = " with at least one entry" if required else ""
        return [f"{where} must be a list{suffix}"]
    if required and not value:
        return [f"{where} must not be empty"]
    return [
        f"{where}[{index}] must be a non-empty string"
        for index, item in enumerate(value)
        if not _non_empty_str(item)
    ]


def _section_errors(sections: Any) -> list[str]:
    if sections is None:
        return []
    if not isinstance(sections, list):
        return ["sections must be a list"]
    errors: list[str] = []
    for index, section in enumerate(sections):
        where = f"sections[{index}]"
        if not isinstance(section, dict):
            errors.append(f"{where} must be an object")
            continue
        if not _non_empty_str(section.get("heading")):
            errors.append(f"{where}.heading is required")
        if section.get("paragraphs") is not None:
            errors.extend(
                _check_string_list(
                    section.get("paragraphs"), f"{where}.paragraphs", required=False
                )
            )
        if section.get("bullets") is not None:
            errors.extend(
                _check_string_list(
                    section.get("bullets"), f"{where}.bullets", required=False
                )
            )
    return errors


def _term_errors(terms: Any) -> list[str]:
    if terms is None:
        return []
    if not isinstance(terms, list):
        return ["terms must be a list"]
    errors: list[str] = []
    for index, term in enumerate(terms):
        where = f"terms[{index}]"
        if not isinstance(term, dict):
            errors.append(f"{where} must be an object")
            continue
        if not _non_empty_str(term.get("term")):
            errors.append(f"{where}.term is required")
        if not _non_empty_str(term.get("explanation")):
            errors.append(f"{where}.explanation is required")
    return errors


def _check_series_errors(
    series: Any, labels: Any, where: str
) -> list[str]:
    if not isinstance(series, list) or not series:
        return [f"{where}.series must be a non-empty list"]
    errors: list[str] = []
    for index, item in enumerate(series):
        item_where = f"{where}.series[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{item_where} must be an object")
            continue
        if not _non_empty_str(item.get("name")):
            errors.append(f"{item_where}.name is required")
        values = item.get("values")
        if not isinstance(values, list) or not values:
            errors.append(f"{item_where}.values must be a non-empty list")
            continue
        if any(not is_number(value) for value in values):
            errors.append(f"{item_where}.values must contain finite numbers")
        if isinstance(labels, list) and len(values) != len(labels):
            errors.append(f"{item_where}.values must match labels length")
    return errors


def _pie_advice_text(chart: dict[str, Any]) -> str:
    parts: list[str] = []
    for key in ("title", "unit"):
        value = chart.get(key)
        if isinstance(value, str):
            parts.append(value)
    labels = chart.get("labels")
    if isinstance(labels, list):
        parts.extend(label for label in labels if isinstance(label, str))
    return "\n".join(parts)


def _has_pie_advice(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in PIE_ADVICE_MARKERS) or bool(
        PIE_ADVICE_RE.search(text)
    )


def _chart_errors(charts_value: Any, source_ids: set[str]) -> list[str]:
    if charts_value is None:
        return []
    if not isinstance(charts_value, list):
        return ["charts must be a list"]
    errors: list[str] = []
    for index, chart in enumerate(charts_value):
        where = f"charts[{index}]"
        if not isinstance(chart, dict):
            errors.append(f"{where} must be an object")
            continue
        if not _non_empty_str(chart.get("title")):
            errors.append(f"{where}.title is required")
        chart_type = chart.get("type")
        if chart_type not in ("bar", "line", "pie"):
            errors.append(f"{where}.type must be 'bar', 'line', or 'pie'")
        labels = chart.get("labels")
        values = chart.get("values")
        series = chart.get("series")
        labels_ok = isinstance(labels, list) and bool(labels)
        if not isinstance(labels, list) or not labels:
            errors.append(f"{where}.labels must be a non-empty list")
        elif any(not _non_empty_str(label) for label in labels):
            errors.append(f"{where}.labels must contain non-empty strings")
            labels_ok = False
        if series is not None:
            if chart_type == "pie":
                errors.append(f"{where}.series is not allowed for pie charts")
            if values is not None:
                errors.append(f"{where}: use either values or series, not both")
            errors.extend(_check_series_errors(series, labels, where))
        else:
            if not isinstance(values, list) or not values:
                errors.append(f"{where}.values must be a non-empty list")
            else:
                if any(not is_number(value) for value in values):
                    errors.append(f"{where}.values must contain finite numbers")
                else:
                    if isinstance(labels, list) and len(values) != len(labels):
                        errors.append(f"{where}.values must match labels length")
                    if chart_type == "pie":
                        if len(values) < 2:
                            errors.append(f"{where}.pie chart needs at least two parts")
                        if any(value <= 0 for value in values):
                            errors.append(f"{where}.pie chart values must be positive")
                        if _has_pie_advice(_pie_advice_text(chart)):
                            errors.append(
                                f"{where}.pie chart must show sourced part-of-whole "
                                "data, not a suggested portfolio allocation"
                            )
        if not _non_empty_str(chart.get("unit")):
            errors.append(f"{where}.unit is required")
        source_id = chart.get("source_id")
        if not _non_empty_str(source_id):
            errors.append(f"{where}.source_id is required")
        elif source_id not in source_ids:
            errors.append(f"{where}.source_id '{source_id}' is not in sources")
        if not is_iso_date(chart.get("as_of")):
            errors.append(f"{where}.as_of must be a YYYY-MM-DD date")
    return errors


def _diagram_errors(diagrams: Any) -> list[str]:
    if diagrams is None:
        return []
    if not isinstance(diagrams, list):
        return ["diagrams must be a list"]
    errors: list[str] = []
    for index, diagram in enumerate(diagrams):
        where = f"diagrams[{index}]"
        if not isinstance(diagram, dict):
            errors.append(f"{where} must be an object")
            continue
        if not _non_empty_str(diagram.get("title")):
            errors.append(f"{where}.title is required")
        if diagram.get("hypothetical") is not True:
            errors.append(
                f"{where}.hypothetical must be true: concept diagrams use "
                "labelled hypothetical examples"
            )
        nodes = diagram.get("nodes")
        node_ids: set[str] = set()
        if not isinstance(nodes, list) or len(nodes) < 2:
            errors.append(f"{where}.nodes must be a list with at least two nodes")
        else:
            for node_index, node in enumerate(nodes):
                node_where = f"{where}.nodes[{node_index}]"
                if not isinstance(node, dict):
                    errors.append(f"{node_where} must be an object")
                    continue
                node_id = node.get("id")
                if not _non_empty_str(node_id):
                    errors.append(f"{node_where}.id is required")
                elif node_id in node_ids:
                    errors.append(f"{node_where}.id '{node_id}' is duplicated")
                else:
                    node_ids.add(node_id)
                if not _non_empty_str(node.get("label")):
                    errors.append(f"{node_where}.label is required")
                if node.get("detail") is not None and not _non_empty_str(
                    node.get("detail")
                ):
                    errors.append(f"{node_where}.detail must be a non-empty string")
        edges = diagram.get("edges")
        if not isinstance(edges, list):
            errors.append(f"{where}.edges must be a list")
        else:
            for edge_index, edge in enumerate(edges):
                edge_where = f"{where}.edges[{edge_index}]"
                if not isinstance(edge, dict):
                    errors.append(f"{edge_where} must be an object")
                    continue
                for key in ("from", "to"):
                    endpoint = edge.get(key)
                    if not _non_empty_str(endpoint):
                        errors.append(f"{edge_where}.{key} is required")
                    elif endpoint not in node_ids:
                        errors.append(
                            f"{edge_where}.{key} '{endpoint}' is not a node id"
                        )
                if edge.get("label") is not None and not _non_empty_str(
                    edge.get("label")
                ):
                    errors.append(f"{edge_where}.label must be a non-empty string")
    return errors


def validate_document(payload: Any) -> None:
    """Raise ValidationError with every report-level problem found."""
    if not isinstance(payload, dict):
        raise ValidationError(["report must be an object"])
    sources = payload.get("sources")
    figures = payload.get("figures")
    errors = validate_sources(sources)
    errors.extend(validate_figures(figures, sources))
    if not _non_empty_str(payload.get("title")):
        errors.append("title is required")
    if not is_iso_date(payload.get("as_of")):
        errors.append("as_of must be a YYYY-MM-DD date")
    errors.extend(_check_string_list(payload.get("summary"), "summary", required=True))
    errors.extend(_check_string_list(payload.get("risks"), "risks", required=True))
    errors.extend(_section_errors(payload.get("sections")))
    errors.extend(_term_errors(payload.get("terms")))
    source_ids: set[str] = set()
    if isinstance(sources, list):
        for source in sources:
            if isinstance(source, dict) and _non_empty_str(source.get("id")):
                source_ids.add(source["id"])
    errors.extend(_chart_errors(payload.get("charts"), source_ids))
    errors.extend(_diagram_errors(payload.get("diagrams")))
    if errors:
        raise ValidationError(errors)


def _esc(value: Any) -> str:
    return escape("" if value is None else str(value), quote=True)


def _format_number(value: Any) -> str:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return _esc(value)
    text = format(number, ",f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in {"", "-0"} else text


def _source_link(source: dict[str, Any] | None) -> str:
    if not source:
        return "—"
    title = _esc(source.get("title"))
    url = source.get("url")
    if isinstance(url, str) and is_http_url(url):
        return f'<a href="{_esc(url)}">{title}</a>'
    return title


def _render_summary(summary: list[str]) -> str:
    items = "".join(f"<li>{_esc(item)}</li>" for item in summary)
    return f'<section class="summary"><h2>ملخص سريع</h2><ul>{items}</ul></section>'


def _render_sections(sections: list[dict[str, Any]] | None) -> str:
    blocks: list[str] = []
    for section in sections or []:
        parts = [f'<section class="narrative"><h2>{_esc(section["heading"])}</h2>']
        paragraphs = section.get("paragraphs") or []
        if paragraphs:
            parts.extend(f"<p>{_esc(item)}</p>" for item in paragraphs)
        bullets = section.get("bullets") or []
        if bullets:
            items = "".join(f"<li>{_esc(item)}</li>" for item in bullets)
            parts.append(f"<ul>{items}</ul>")
        parts.append("</section>")
        blocks.append("".join(parts))
    return "".join(blocks)


def _render_figures(
    figures: list[dict[str, Any]], source_by_id: dict[str, dict[str, Any]]
) -> str:
    if not figures:
        body = "<p>مفيش أرقام مسجلة في التقرير ده.</p>"
    else:
        rows: list[str] = []
        for figure in figures:
            status = str(figure.get("status"))
            value = figure.get("value")
            value_text = "—" if value is None else _format_number(value)
            source = source_by_id.get(figure.get("source_id") or "")
            status_parts = [
                f'<span class="status status-{_esc(status)}">'
                f"{_esc(STATUS_LABELS.get(status, status))}</span>"
            ]
            detail = figure.get("note") or figure.get("reason")
            if detail:
                status_parts.append(f'<span class="status-detail">{_esc(detail)}</span>')
            rows.append(
                f"<tr><td>{_esc(figure.get('label'))}</td>"
                f'<td class="num">{value_text}</td>'
                f"<td>{_esc(figure.get('unit'))}</td>"
                f'<td class="date">{_esc(figure.get("as_of"))}</td>'
                f"<td>{_source_link(source)}</td>"
                f"<td>{''.join(status_parts)}</td></tr>"
            )
        body = (
            "<table><thead><tr><th>البند</th><th>القيمة</th><th>الوحدة</th>"
            "<th>تاريخ الرقم</th><th>المصدر</th><th>الحالة</th></tr></thead>"
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
    return f'<section class="figures"><h2>الأرقام والمصادر</h2>{body}</section>'


def _chart_series_names(chart: dict[str, Any]) -> list[str]:
    if chart["type"] == "pie":
        return [str(label) for label in chart["labels"]]
    series = chart.get("series")
    if series:
        return [str(item["name"]) for item in series]
    return ["البيانات"]


def _render_chart_svg(chart: dict[str, Any], interactive: bool) -> str:
    if chart["type"] == "pie":
        return charts.pie_chart_svg(
            chart["labels"],
            chart["values"],
            title="",
            unit="",
            interactive=interactive,
        )
    series = chart.get("series")
    series_data = (
        [(item["name"], item["values"]) for item in series] if series else None
    )
    draw = charts.bar_chart_svg if chart["type"] == "bar" else charts.line_chart_svg
    if series_data is not None:
        return draw(
            chart["labels"],
            None,
            series=series_data,
            title="",
            unit="",
            interactive=interactive,
        )
    return draw(
        chart["labels"],
        chart["values"],
        title="",
        unit="",
        interactive=interactive,
    )


def _render_chart_legend(
    chart: dict[str, Any], chart_id: str, interactive: bool
) -> str:
    names = _chart_series_names(chart)
    if chart["type"] == "pie":
        entries = [
            (name, _format_number(chart["values"][index]), charts.series_color(index))
            for index, name in enumerate(names)
        ]
    else:
        entries = [
            (name, "", charts.series_color(index))
            for index, name in enumerate(names)
        ]
    if interactive:
        buttons = "".join(
            f'<button type="button" class="legend-button" '
            f'data-toggle-series="{index}" data-chart-target="{chart_id}" '
            f'aria-pressed="true">'
            f'<span class="swatch" style="background:{color}"></span>'
            f"{_esc(name)}</button>"
            for index, (name, _, color) in enumerate(entries)
        )
        return (
            '<div class="chart-legend" role="group" '
            f'aria-label="إظهار وإخفاء السلاسل">{buttons}</div>'
        )
    items = "".join(
        f'<li><span class="swatch" style="background:{color}"></span>'
        f"{_esc(name)}"
        + (f": {_esc(value)} {_esc(chart['unit'])}" if value else "")
        + "</li>"
        for name, value, color in entries
    )
    return f'<ul class="chart-legend">{items}</ul>'


def _render_charts(
    chart_items: list[dict[str, Any]] | None,
    source_by_id: dict[str, dict[str, Any]],
    *,
    interactive: bool = False,
) -> str:
    heading = '<section class="charts" id="charts"><h2>الرسوم البيانية</h2>'
    if not chart_items:
        return (
            heading
            + '<p class="data-gap-message">مفيش بيانات كفاية للرسم البياني، '
            "والفجوة دي مسجلة في قسم فجوات البيانات.</p></section>"
        )
    blocks: list[str] = []
    for index, chart in enumerate(chart_items):
        chart_id = f"chart-{index}"
        svg = _render_chart_svg(chart, interactive)
        legend = _render_chart_legend(chart, chart_id, interactive)
        detail = (
            '<div class="chart-detail" role="status" aria-live="polite">'
            "حرّك أو اضغط على أي عنصر في الرسم، أو استخدم أزرار الظهور "
            "والإخفاء، لعرض التفاصيل.</div>"
            if interactive
            else ""
        )
        source = source_by_id.get(chart["source_id"])
        figure_class = "chart chart-interactive" if interactive else "chart"
        blocks.append(
            f'<figure class="{figure_class}" data-chart-id="{chart_id}" '
            f'data-chart-type="{_esc(chart["type"])}" '
            f'data-unit="{_esc(chart["unit"])}">'
            + detail
            + svg
            + legend
            + f'<figcaption><strong>{_esc(chart["title"])}</strong> '
            f'({_esc(chart["unit"])}) — المصدر: {_source_link(source)} '
            f'— بتاريخ {_esc(chart["as_of"])}</figcaption>'
            + "</figure>"
        )
    return heading + "".join(blocks) + "</section>"


def _render_diagrams(
    diagrams: list[dict[str, Any]] | None, *, interactive: bool = False
) -> str:
    if not diagrams:
        return ""
    blocks: list[str] = []
    for index, diagram in enumerate(diagrams):
        nodes = diagram["nodes"]
        labels_by_id = {node["id"]: node["label"] for node in nodes}
        parts = [
            f'<figure class="diagram" data-diagram-id="diagram-{index}">',
            f'<figcaption class="diagram-title"><strong>{_esc(diagram["title"])}'
            '</strong> <span class="hypothetical">مثال افتراضي</span></figcaption>',
            '<div class="diagram-nodes" role="group" '
            'aria-label="عقد الرسم التوضيحي">',
        ]
        for node in nodes:
            label = _esc(node["label"])
            detail_text = node.get("detail") or ""
            if interactive:
                parts.append(
                    f'<button type="button" class="diagram-node" '
                    f'data-node-id="{_esc(node["id"])}" '
                    f'data-node-label="{label}" '
                    f'data-node-detail="{_esc(detail_text)}">{label}</button>'
                )
            else:
                parts.append(f'<div class="diagram-node">{label}</div>')
        parts.append("</div>")
        edges = diagram.get("edges") or []
        if edges:
            items: list[str] = []
            for edge in edges:
                prefix = (
                    f"{_esc(edge['label'])}: " if edge.get("label") else ""
                )
                items.append(
                    f"<li>{prefix}{_esc(labels_by_id[edge['from']])} إلى "
                    f"{_esc(labels_by_id[edge['to']])}</li>"
                )
            parts.append(
                '<ul class="diagram-edges">' + "".join(items) + "</ul>"
            )
        if interactive:
            parts.append(
                '<div class="diagram-detail" role="status" aria-live="polite">'
                "اضغط على أي مربع تشوف شرحه.</div>"
            )
        else:
            details = [
                f'<dt>{_esc(node["label"])}</dt><dd>{_esc(node["detail"])}</dd>'
                for node in nodes
                if node.get("detail")
            ]
            if details:
                parts.append(
                    '<dl class="diagram-details">' + "".join(details) + "</dl>"
                )
        parts.append("</figure>")
        blocks.append("".join(parts))
    return (
        '<section class="diagrams"><h2>رسوم توضيحية</h2>'
        + "".join(blocks)
        + "</section>"
    )


def _render_gaps(
    gaps: list[dict[str, Any]], source_by_id: dict[str, dict[str, Any]]
) -> str:
    if not gaps:
        body = "<p>مفيش فجوات بيانات مسجلة في التقرير ده.</p>"
    else:
        rows: list[str] = []
        for gap in gaps:
            status = str(gap.get("status") or "")
            value = gap.get("value")
            value_text = "—" if value is None else _format_number(value)
            source = source_by_id.get(gap.get("source_id") or "")
            reason = gap.get("reason") or (
                CONFLICT_REASON if status == "conflict" else "—"
            )
            rows.append(
                f"<tr><td>{_esc(gap.get('label'))}</td>"
                f'<td><span class="status status-{_esc(status)}">'
                f"{_esc(STATUS_LABELS.get(status, status))}</span></td>"
                f'<td class="num">{value_text}</td>'
                f"<td>{_esc(reason)}</td>"
                f"<td>{_source_link(source)}</td>"
                f'<td class="date">{_esc(gap.get("as_of"))}</td></tr>'
            )
        body = (
            "<table><thead><tr><th>البند</th><th>الحالة</th><th>القيمة</th>"
            "<th>السبب / الملاحظة</th><th>المصدر</th><th>تاريخ الرقم</th>"
            f'</tr></thead><tbody>{"".join(rows)}</tbody></table>'
        )
    return f'<section class="gaps" id="data-gaps"><h2>فجوات البيانات</h2>{body}</section>'


def _render_risks(risks: list[str]) -> str:
    items = "".join(f"<li>{_esc(item)}</li>" for item in risks)
    return (
        '<section class="risks"><h2>المخاطر وإيه اللي البيانات مش بتقوله</h2>'
        f"<ul>{items}</ul></section>"
    )


def _render_terms(terms: list[dict[str, Any]] | None) -> str:
    if not terms:
        return ""
    rows = "".join(
        f"<tr><td><strong>{_esc(term['term'])}</strong></td>"
        f"<td>{_esc(term['explanation'])}</td></tr>"
        for term in terms
    )
    return (
        '<section class="terms"><h2>مصطلحات بسيطة</h2>'
        "<table><thead><tr><th>المصطلح</th><th>يعني إيه</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></section>"
    )


def _render_sources(sources: list[dict[str, Any]]) -> str:
    rows = "".join(
        f'<tr><td>{_esc(source["id"])}</td>'
        f"<td>{_esc(source['title'])}</td>"
        f'<td class="url-cell"><a href="{_esc(source["url"])}">'
        f"{_esc(source['url'])}</a></td>"
        f'<td class="date">{_esc(source["accessed"])}</td></tr>'
        for source in sources
    )
    return (
        '<section class="sources"><h2>المصادر</h2>'
        "<table><thead><tr><th>الكود</th><th>المصدر</th><th>الرابط</th>"
        f'<th>تاريخ الوصول</th></tr></thead><tbody>{rows}</tbody></table></section>'
    )


def _font_css(fonts_dir: Path) -> str:
    rules: list[str] = []
    for weight, filename in (
        ("normal", "NotoNaskhArabic-Regular.ttf"),
        ("bold", "NotoNaskhArabic-Bold.ttf"),
    ):
        path = fonts_dir / filename
        if not path.is_file():
            continue
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        rules.append(
            "@font-face{font-family:'AI4I Arabic';font-style:normal;"
            f"font-weight:{weight};src:url(data:font/ttf;base64,{data}) "
            "format('truetype');}"
        )
    return "\n".join(rules)


def render_html(payload: Any) -> str:
    """Validate the payload and return the full Arabic RTL HTML document."""
    validate_document(payload)
    template = (ASSETS_DIR / "report.html").read_text(encoding="utf-8")
    css = (ASSETS_DIR / "report.css").read_text(encoding="utf-8")
    fonts = _font_css(ASSETS_DIR / "fonts")
    if fonts:
        css = fonts + "\n" + css
    disclaimer = (REFERENCES_DIR / "disclaimer.txt").read_text(
        encoding="utf-8"
    ).strip()
    source_by_id = {source["id"]: source for source in payload["sources"]}
    figures = payload["figures"]
    content = "".join(
        [
            _render_summary(payload["summary"]),
            _render_sections(payload.get("sections")),
            _render_figures(figures, source_by_id),
            _render_charts(payload.get("charts"), source_by_id),
            _render_diagrams(payload.get("diagrams")),
            _render_gaps(data_gaps(figures), source_by_id),
            _render_risks(payload["risks"]),
            _render_terms(payload.get("terms")),
            _render_sources(payload["sources"]),
        ]
    )
    return Template(template).substitute(
        title=_esc(payload["title"]),
        as_of=_esc(payload["as_of"]),
        css=css,
        content=content,
        disclaimer_top=_esc(disclaimer),
        disclaimer_bottom=_esc(disclaimer),
    )


def render_interactive_html(payload: Any) -> str:
    """Validate and return the self-contained offline interactive HTML report."""
    validate_document(payload)
    template = (ASSETS_DIR / "report-interactive.html").read_text(
        encoding="utf-8"
    )
    css = "\n".join(
        [
            (ASSETS_DIR / "report.css").read_text(encoding="utf-8"),
            (ASSETS_DIR / "report-interactive.css").read_text(encoding="utf-8"),
        ]
    )
    fonts = _font_css(ASSETS_DIR / "fonts")
    if fonts:
        css = fonts + "\n" + css
    script = (ASSETS_DIR / "report-interactive.js").read_text(encoding="utf-8")
    disclaimer = (REFERENCES_DIR / "disclaimer.txt").read_text(
        encoding="utf-8"
    ).strip()
    source_by_id = {source["id"]: source for source in payload["sources"]}
    figures = payload["figures"]
    content = "".join(
        [
            _render_summary(payload["summary"]),
            _render_sections(payload.get("sections")),
            _render_figures(figures, source_by_id),
            _render_charts(
                payload.get("charts"), source_by_id, interactive=True
            ),
            _render_diagrams(payload.get("diagrams"), interactive=True),
            _render_gaps(data_gaps(figures), source_by_id),
            _render_risks(payload["risks"]),
            _render_terms(payload.get("terms")),
            _render_sources(payload["sources"]),
        ]
    )
    return Template(template).substitute(
        title=_esc(payload["title"]),
        as_of=_esc(payload["as_of"]),
        css=css,
        content=content,
        disclaimer_top=_esc(disclaimer),
        disclaimer_bottom=_esc(disclaimer),
        script=script,
    )


def _candidate_browser_paths() -> list[Path]:
    """Return common Google Chrome and Microsoft Edge executable paths."""
    if sys.platform == "win32":
        roots = [
            Path(value)
            for value in (
                os.environ.get("PROGRAMFILES"),
                os.environ.get("PROGRAMFILES(X86)"),
                os.environ.get("LOCALAPPDATA"),
            )
            if value
        ]
        chrome = [
            root / "Google" / "Chrome" / "Application" / "chrome.exe"
            for root in roots
        ]
        edge = [
            root / "Microsoft" / "Edge" / "Application" / "msedge.exe"
            for root in roots
        ]
        return [*chrome, *edge]
    if sys.platform == "darwin":
        return [
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        ]
    candidates: list[Path] = []
    for name in (
        "google-chrome",
        "google-chrome-stable",
        "microsoft-edge",
        "microsoft-edge-stable",
    ):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    return candidates


def installed_browser_path() -> Path | None:
    """Return an installed Chrome or Edge executable, or None."""
    return next(
        (path for path in _candidate_browser_paths() if path.is_file()), None
    )


def render_pdf(payload: Any, out_path: str | Path) -> Path:
    """Validate, render HTML, and write the PDF through installed Chrome/Edge."""
    html = render_html(payload)
    target = Path(out_path)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise ReportRenderError(
            "PDF rendering needs Playwright. Ask the user before installing it "
            "or downloading Chromium. With permission run: python -m pip install "
            "-r requirements.txt, and only if no Chrome or Edge is installed: "
            "python -m playwright install chromium"
        ) from exc

    executable = installed_browser_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            options = (
                {"executable_path": str(executable)}
                if executable is not None
                else {}
            )
            browser = playwright.chromium.launch(**options)
            try:
                page = browser.new_page()
                page.set_content(html, wait_until="load")
                page.pdf(
                    path=str(target),
                    format="A4",
                    print_background=True,
                    margin={
                        "top": "18mm",
                        "bottom": "18mm",
                        "left": "16mm",
                        "right": "16mm",
                    },
                )
            finally:
                browser.close()
    except Exception as exc:
        if executable is None:
            raise ReportRenderError(
                "No installed Chrome or Edge found, and Playwright Chromium could "
                "not start. Ask the user before downloading Chromium; if they "
                "agree run: python -m playwright install chromium. Details: "
                + str(exc)
            ) from exc
        raise ReportRenderError(
            f"PDF rendering with installed browser {executable} failed. Details: "
            + str(exc)
        ) from exc
    return target


def load_report_file(data_path: str | Path) -> Any:
    """Read report.json from a workspace path (UTF-8, BOM tolerated)."""
    with Path(data_path).open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def render_report_file(data_path: str | Path, out_path: str | Path) -> Path:
    """Load, validate, and render report.json to a PDF file."""
    payload = load_report_file(data_path)
    validate_document(payload)
    return render_pdf(payload, out_path)
