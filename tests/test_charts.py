"""Tests for inline SVG charts in ai4i.charts.

Status: written, not tested (2026-12-23).
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from decimal import Decimal

import pytest

from ai4i.charts import (
    ChartError,
    bar_chart_svg,
    line_chart_svg,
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
