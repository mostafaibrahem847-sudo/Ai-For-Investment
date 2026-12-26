"""Tests for inline SVG charts in ai4i.charts.

Status: pytest passing (2026-12-25).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from decimal import Decimal

import pytest

from ai4i.charts import (
    ChartError,
    bar_chart_svg,
    line_chart_svg,
    pie_chart_svg,
)


def parse_svg(markup: str) -> ET.Element:
    assert markup.startswith("<svg ")
    assert markup.endswith("</svg>")
    return ET.fromstring(markup)


def all_text(markup: str) -> str:
    root = parse_svg(markup)
    return " ".join(node.text or "" for node in root.iter())


def test_bar_chart_contains_labels_values_and_title():
    markup = bar_chart_svg(
        ["أول", "تاني", "تالت"],
        [10, -2.5, Decimal("3.25")],
        title="مقارنة",
        unit="في المية",
    )
    root = parse_svg(markup)
    assert root.attrib["viewBox"] == "0 0 640 280"
    text = all_text(markup)
    for expected in ("مقارنة (في المية)", "أول", "تاني", "تالت", "10", "-2.5", "3.25"):
        assert expected in text
    rects = [node for node in root.iter() if node.tag.endswith("rect")]
    # Background rectangle plus one bar per value.
    assert len(rects) == 4
    assert all(float(rect.attrib["height"]) > 0 for rect in rects[1:])


def test_bar_chart_handles_all_zero_and_single_value():
    markup = bar_chart_svg(["بند"], [0])
    parse_svg(markup)
    assert "0" in all_text(markup)


def test_line_chart_contains_points_labels_and_values():
    markup = line_chart_svg(
        ["2026-01", "2026-02", "2026-03", "2026-04"],
        [100, 110, 99, 103.95],
        title="تغير",
        unit="نقطة",
    )
    root = parse_svg(markup)
    assert root.attrib["viewBox"] == "0 0 640 280"
    text = all_text(markup)
    for expected in ("تغير (نقطة)", "2026-01", "2026-04", "100", "110", "99", "103.95"):
        assert expected in text
    circles = [node for node in root.iter() if node.tag.endswith("circle")]
    assert len(circles) == 4
    polylines = [node for node in root.iter() if node.tag.endswith("polyline")]
    assert len(polylines) == 1
    assert len(polylines[0].attrib["points"].split()) == 4


def test_line_chart_single_point_works():
    markup = line_chart_svg(["يوم"], [5])
    root = parse_svg(markup)
    circles = [node for node in root.iter() if node.tag.endswith("circle")]
    assert len(circles) == 1
    labels = [node for node in root.iter() if node.tag.endswith("text") and node.text == "يوم"]
    assert labels[0].attrib["text-anchor"] == "middle"


def test_line_chart_edge_labels_anchor_inside_the_svg():
    markup = line_chart_svg(
        ["2026-11-30", "2026-12-23", "2026-12-27"],
        [12.5, 12.1, 11.9],
    )
    root = parse_svg(markup)
    labels = {
        node.text: node
        for node in root.iter()
        if node.tag.endswith("text") and node.text in {"2026-11-30", "2026-12-23", "2026-12-27"}
    }
    assert labels["2026-11-30"].attrib["text-anchor"] == "start"
    assert labels["2026-12-23"].attrib["text-anchor"] == "middle"
    assert labels["2026-12-27"].attrib["text-anchor"] == "end"
    assert float(labels["2026-12-27"].attrib["x"]) <= 640 - 22


def test_chart_escapes_xml_text():
    markup = bar_chart_svg(
        ["<أ&ب>"],
        [1],
        title='عنوان "اختبار" & <tag>',
        unit="وحدة",
    )
    parse_svg(markup)
    assert "&lt;أ&amp;ب&gt;" in markup
    assert "<tag>" not in markup
    assert "&quot;اختبار&quot;" in markup
    root = parse_svg(markup)
    joined = " ".join(node.text or "" for node in root.iter())
    assert '<أ&ب>' in joined
    assert 'عنوان "اختبار" & <tag>' in joined


@pytest.mark.parametrize(
    ("labels", "values"),
    [
        ([], []),
        (["أ"], []),
        (["أ", "ب"], [1]),
        (["أ"], [1, 2]),
        ("أ", [1]),
        (["أ"], "1"),
        (["أ"], [None]),
        (["أ"], [True]),
        (["أ"], ["1.5"]),
        (["أ"], [float("nan")]),
        (["أ"], [float("inf")]),
        ([""], [1]),
        (["  "], [1]),
        ([1], [1]),
    ],
)
@pytest.mark.parametrize("draw", [bar_chart_svg, line_chart_svg])
def test_charts_reject_bad_data(draw, labels, values):
    with pytest.raises(ChartError):
        draw(labels, values)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"width": 239},
        {"width": 300, "height": 159},
        {"width": True},
        {"height": "280"},
        {"unit": 5},
        {"title": 5},
    ],
)
@pytest.mark.parametrize("draw", [bar_chart_svg, line_chart_svg])
def test_charts_reject_bad_options(draw, kwargs):
    with pytest.raises(ChartError):
        draw(["أ"], [1], **kwargs)


def test_empty_title_omits_heading_text():
    markup = line_chart_svg(["أ"], [1], title="", unit="")
    root = parse_svg(markup)
    texts = [node.text for node in root.iter() if node.tag.endswith("text")]
    assert "أ" in texts
    assert not any(text and "(" in text for text in texts)


def test_pie_chart_draws_slices_with_labels_and_values():
    markup = pie_chart_svg(
        ["أول", "تاني", "تالت"],
        [50, 30, 20],
        title="توزيع",
        unit="في المية",
    )
    root = parse_svg(markup)
    assert root.attrib["viewBox"] == "0 0 640 320"
    paths = [node for node in root.iter() if node.tag.endswith("path")]
    assert len(paths) == 3
    assert [node.attrib["data-label"] for node in paths] == ["أول", "تاني", "تالت"]
    assert [node.attrib["data-series"] for node in paths] == ["0", "1", "2"]
    assert len({node.attrib["fill"] for node in paths}) == 3
    text = all_text(markup)
    for expected in ("توزيع (في المية)", "50", "30", "20"):
        assert expected in text


@pytest.mark.parametrize(
    ("labels", "values"),
    [
        (["أ"], [1]),
        (["أ", "ب"], [1, 0]),
        (["أ", "ب"], [1, -2]),
        (["أ", "ب"], [1, float("nan")]),
        ("أ", [1]),
    ],
)
def test_pie_chart_rejects_bad_part_of_whole_data(labels, values):
    with pytest.raises(ChartError):
        pie_chart_svg(labels, values)


def test_multi_series_bar_and_line_charts_group_series():
    bar = bar_chart_svg(
        ["أ", "ب"],
        None,
        series=[("الأولى", [1, 2]), ("التانية", [3, 4])],
    )
    root = parse_svg(bar)
    bars = [
        node
        for node in root.iter()
        if node.tag.endswith("rect") and node.attrib.get("data-series") is not None
    ]
    assert len(bars) == 4
    assert {node.attrib["data-series"] for node in bars} == {"0", "1"}
    assert {node.attrib["data-series-name"] for node in bars} == {
        "الأولى",
        "التانية",
    }

    line = line_chart_svg(
        ["أ", "ب"],
        None,
        series=[("الأولى", [1, 2]), ("التانية", [3, 4])],
    )
    root = parse_svg(line)
    polylines = [node for node in root.iter() if node.tag.endswith("polyline")]
    assert len(polylines) == 2
    assert [node.attrib["data-series"] for node in polylines] == ["0", "1"]
    circles = [
        node
        for node in root.iter()
        if node.tag.endswith("circle") and node.attrib.get("data-series") is not None
    ]
    assert len(circles) == 4


def test_interactive_charts_add_keyboard_focusable_points():
    bar = bar_chart_svg(
        ["أ", "ب"], [1, 2], series=None, interactive=True
    )
    root = parse_svg(bar)
    bars = [
        node
        for node in root.iter()
        if node.tag.endswith("rect") and node.attrib.get("data-label")
    ]
    assert len(bars) == 2
    assert all(node.attrib.get("tabindex") == "0" for node in bars)
    assert all(node.attrib.get("role") == "img" for node in bars)

    line = line_chart_svg(["أ", "ب"], [1, 2], interactive=True)
    root = parse_svg(line)
    hits = [
        node
        for node in root.iter()
        if node.tag.endswith("circle") and node.attrib.get("class") == "chart-hit"
    ]
    assert len(hits) == 2
    assert all(node.attrib.get("tabindex") == "0" for node in hits)
    assert all(node.attrib.get("data-label") in {"أ", "ب"} for node in hits)

    pie = pie_chart_svg(["أ", "ب"], [60, 40], interactive=True)
    root = parse_svg(pie)
    paths = [node for node in root.iter() if node.tag.endswith("path")]
    assert len(paths) == 2
    assert all(node.attrib.get("tabindex") == "0" for node in paths)


@pytest.mark.parametrize(
    ("values", "series"),
    [
        ([1, 2], [("أ", [1, 2])]),
        (None, []),
        (None, [("", [1, 2])]),
        (None, [("أ", [1])]),
        (None, [("أ", [1, "2"])]),
        (None, ["bad"]),
    ],
)
@pytest.mark.parametrize("draw", [bar_chart_svg, line_chart_svg])
def test_multi_series_rejects_bad_series(draw, values, series):
    with pytest.raises(ChartError):
        draw(["أ", "ب"], values, series=series)
