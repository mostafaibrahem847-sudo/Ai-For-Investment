"""Tests for extracting numbers from user files and requiring confirmation.

Status: written, not tested (2026-12-23).
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from ai4i.extract import (
    ExtractionError,
    confirm,
    confirmed_only,
    extract_csv,
    extract_kv_lines,
    normalize_digits,
    parse_number,
    propose_rows,
    read_text_file,
    split_value_unit,
)


def test_normalize_digits_converts_arabic_indic_digits_and_separators():
    assert normalize_digits("١٢٣٫٤٥") == "123.45"
    assert normalize_digits("۱۲۳٬۴۵۶") == "123,456"
    assert normalize_digits("abc 12") == "abc 12"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1234", "1234"),
        ("1,234", "1234"),
        ("1,234.50", "1234.5"),
        ("-1,234.50", "-1234.5"),
        ("+12.5", "12.5"),
        ("(1,234.50)", "-1234.5"),
        ("12.5%", "12.5"),
        ("12.5 %", "12.5"),
        ("(12.5%)", "-12.5"),
        ("  (12.5%)  ", "-12.5"),
        ("١٢٣٫٥", "123.5"),
        ("١٢٣٪", "123"),
    ],
)
def test_parse_number_accepts_clear_formats(raw, expected):
    assert parse_number(raw) == Decimal(expected)


def test_parse_number_accepts_numeric_types():
    assert parse_number(5) == Decimal("5")
    assert parse_number(2.5) == Decimal("2.5")
    assert parse_number(Decimal("3.140")) == Decimal("3.14")
    assert parse_number(Decimal("0")) == Decimal("0")
    assert parse_number(0.1) == Decimal("0.1")


@pytest.mark.parametrize(
    "raw",
    [
        None,
        True,
        False,
        "",
        "   ",
        "abc",
        "12abc",
        "1,23",
        "12,34,567",
        "12.34.56",
        "12 34",
        "1e3",
        "(12.5",
        "12.5)",
        "(--12)",
        "nan",
        "inf",
        "Infinity",
        "12.5.6",
        "12,5",
        [],
        {},
    ],
)
def test_parse_number_rejects_ambiguous_or_non_numeric_text(raw):
    assert parse_number(raw) is None


@pytest.mark.parametrize(
    "raw",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_parse_number_rejects_non_finite_numbers(raw):
    assert parse_number(raw) is None


@pytest.mark.parametrize(
    ("raw", "default_unit", "expected"),
    [
        ("12.5%", "", (Decimal("12.5"), "percent", "12.5%")),
        ("12.5 %", "", (Decimal("12.5"), "percent", "12.5 %")),
        ("٢٣٪", "", (Decimal("23"), "percent", "٢٣٪")),
        ("10 مليون جنيه", "EGP", (Decimal("10"), "مليون جنيه", "10 مليون جنيه")),
        ("1,234.50", "EGP", (Decimal("1234.50"), "EGP", "1,234.50")),
        ("(12.5) جنيه", "EGP", (Decimal("-12.5"), "جنيه", "(12.5) جنيه")),
        ("12.5% زيادة", "", (Decimal("12.5"), "percent", "12.5% زيادة")),
    ],
)
def test_split_value_unit_parses_clear_values(raw, default_unit, expected):
    assert split_value_unit(raw, default_unit=default_unit) == expected


@pytest.mark.parametrize(
    ("raw", "default_unit", "expected"),
    [
        ("12 34", "EGP", (None, "EGP", "12 34")),
        ("12-15", "", (None, "", "12-15")),
        ("12.5.6", "", (None, "", "12.5.6")),
        ("12,5 مليون", "", (None, "", "12,5 مليون")),
        ("12,5%", "", (None, "", "12,5%")),
        ("غير متاح", "EGP", (None, "EGP", "غير متاح")),
        ("", "", (None, "", "")),
        (None, "percent", (None, "percent", "")),
    ],
)
def test_split_value_unit_keeps_value_empty_on_ambiguity(raw, default_unit, expected):
    assert split_value_unit(raw, default_unit=default_unit) == expected


def test_extract_kv_lines_proposes_numbers_and_keeps_unreadable_empty():
    text = (
        "# تعليق\n"
        "\n"
        "سعر الفائدة: 27.25%\n"
        "التضخم: 12.5 %\n"
        "غير واضح: ؟؟\n"
        "بدون نقطتين\n"
        "الأرباح: 1,250 مليون جنيه\n"
        "النمو：5%\n"
    )
    items = extract_kv_lines(text)
    assert [item["label"] for item in items] == [
        "سعر الفائدة",
        "التضخم",
        "غير واضح",
        "الأرباح",
        "النمو",
    ]
    assert items[0] == {
        "label": "سعر الفائدة",
        "raw_value": "27.25%",
        "value": Decimal("27.25"),
        "unit": "percent",
        "status": "proposed",
        "confirmed": False,
    }
    assert items[1]["value"] == Decimal("12.5")
    assert items[1]["unit"] == "percent"
    assert items[1]["status"] == "proposed"
    assert items[2] == {
        "label": "غير واضح",
        "raw_value": "؟؟",
        "value": None,
        "unit": "",
        "status": "unreadable",
        "confirmed": False,
    }
    assert items[3]["value"] == Decimal("1250")
    assert items[3]["unit"] == "مليون جنيه"
    assert items[3]["status"] == "proposed"
    assert items[4]["value"] == Decimal("5")
    assert items[4]["unit"] == "percent"


def test_extract_kv_lines_uses_default_unit_when_value_has_none():
    items = extract_kv_lines("الوديعة: 20\nالنسبة: 12.5%", default_unit="جنيه")
    assert items[0]["value"] == Decimal("20")
    assert items[0]["unit"] == "جنيه"
    assert items[1]["unit"] == "percent"


def test_extract_kv_lines_keeps_comma_decimal_unreadable():
    items = extract_kv_lines("النسبة: 12,5%")
    assert len(items) == 1
    assert items[0]["value"] is None
    assert items[0]["status"] == "unreadable"


CSV_TEXT = (
    "name,revenue,debt,margin\n"
    "شركة أ,100,40,25%\n"
    "شركة ب,غير واضح,25,\n"
    "شركة ج,50,10,5%\n"
)


def extract_company_csv():
    return extract_csv(
        CSV_TEXT,
        label_column="name",
        value_columns=["revenue", "debt", "margin"],
        default_unit="million EGP",
        unit_map={"margin": "ratio"},
    )


def test_extract_csv_proposes_cells_and_percent_wins_over_unit_map():
    items = extract_company_csv()
    assert len(items) == 9
    assert [item["label"] for item in items] == [
        "شركة أ (revenue)",
        "شركة أ (debt)",
        "شركة أ (margin)",
        "شركة ب (revenue)",
        "شركة ب (debt)",
        "شركة ب (margin)",
        "شركة ج (revenue)",
        "شركة ج (debt)",
        "شركة ج (margin)",
    ]
    assert items[0] == {
        "label": "شركة أ (revenue)",
        "raw_value": "100",
        "value": Decimal("100"),
        "unit": "million EGP",
        "status": "proposed",
        "confirmed": False,
    }
    assert items[2]["value"] == Decimal("25")
    assert items[2]["unit"] == "percent"
    assert items[3]["value"] is None
    assert items[3]["unit"] == "million EGP"
    assert items[3]["status"] == "unreadable"
    assert items[5]["value"] is None
    assert items[5]["unit"] == "ratio"
    assert items[5]["status"] == "unreadable"
    assert items[8]["value"] == Decimal("5")
    assert items[8]["unit"] == "percent"
    assert all(item["confirmed"] is False for item in items)


def test_extract_csv_single_value_column_keeps_plain_label():
    items = extract_csv(
        "name,price\nسهم أ,12.50\n",
        label_column="name",
        value_columns=["price"],
        default_unit="EGP",
    )
    assert items == [
        {
            "label": "سهم أ",
            "raw_value": "12.50",
            "value": Decimal("12.50"),
            "unit": "EGP",
            "status": "proposed",
            "confirmed": False,
        }
    ]


def test_extract_csv_rejects_missing_columns_and_empty_input():
    with pytest.raises(ExtractionError) as excinfo:
        extract_csv(
            "name,revenue\nأ,100\n",
            label_column="name",
            value_columns=["debt"],
        )
    assert str(excinfo.value) == "CSV missing columns: debt"

    with pytest.raises(ExtractionError) as excinfo:
        extract_csv("", label_column="name", value_columns=["revenue"])
    assert str(excinfo.value) == "CSV is empty"

    with pytest.raises(ExtractionError):
        extract_csv(
            "name,revenue\nأ,100\n",
            label_column="",
            value_columns=["revenue"],
        )

    with pytest.raises(ExtractionError):
        extract_csv(
            "name,revenue\nأ,100\n",
            label_column="name",
            value_columns=[],
        )


def test_propose_rows_normalizes_screenshot_or_pdf_rows():
    items = propose_rows(
        [
            {"label": "سهم أ", "raw_value": "١٢٫٥٪"},
            {"label": "سهم ب", "raw_value": "مش واضح", "unit": "EGP"},
            {"label": "سهم ج", "raw_value": 123.45, "unit": "EGP"},
            {"label": "سهم د", "raw_value": "20", "unit": "percent"},
        ],
        default_unit="EGP",
    )
    assert items[0]["value"] == Decimal("12.5")
    assert items[0]["unit"] == "percent"
    assert items[0]["status"] == "proposed"
    assert items[1]["value"] is None
    assert items[1]["unit"] == "EGP"
    assert items[1]["status"] == "unreadable"
    assert items[2]["value"] == Decimal("123.45")
    assert items[2]["unit"] == "EGP"
    assert items[2]["status"] == "proposed"
    assert items[3]["value"] == Decimal("20")
    assert items[3]["unit"] == "percent"
    assert all(item["confirmed"] is False for item in items)


def test_propose_rows_rejects_bad_rows():
    with pytest.raises(ExtractionError) as excinfo:
        propose_rows(["not a row"])
    assert str(excinfo.value) == "rows[0] must be an object"

    with pytest.raises(ExtractionError) as excinfo:
        propose_rows([{"raw_value": "5"}])
    assert str(excinfo.value) == "rows[0].label is required"


def sample_items():
    return extract_kv_lines(
        "فائدة: 20%\nتضخم: غير واضح\nربح: 100", default_unit="جنيه"
    )


def test_confirm_marks_only_accepted_numeric_proposals():
    items = sample_items()
    result = confirm(items, [0, 0, 1])
    assert result[0]["confirmed"] is True
    assert result[0]["status"] == "confirmed"
    assert result[1]["confirmed"] is False
    assert result[1]["status"] == "unreadable"
    assert result[1]["value"] is None
    assert result[2]["confirmed"] is False
    assert result[2]["status"] == "proposed"
    assert items[0]["confirmed"] is False
    assert items[0]["status"] == "proposed"

    all_accepted = confirm(items, [0, 1, 2])
    assert all_accepted[1]["confirmed"] is False
    assert all_accepted[1]["status"] == "unreadable"
    assert all_accepted[2]["confirmed"] is True
    assert all_accepted[2]["status"] == "confirmed"
    assert confirm(items, []) == items


@pytest.mark.parametrize("indexes", [[99], [-1], [True], ["0"], [1.0]])
def test_confirm_rejects_invalid_indexes(indexes):
    with pytest.raises(ExtractionError):
        confirm(sample_items(), indexes)


def test_confirm_rejects_batch_with_one_invalid_index():
    items = sample_items()
    with pytest.raises(ExtractionError):
        confirm(items, [0, 99])
    assert items[0]["confirmed"] is False


def test_confirmed_only_returns_confirmed_numeric_items_only():
    items = sample_items()
    confirmed = confirm(items, [0, 2])
    only = confirmed_only(confirmed)
    assert [item["label"] for item in only] == ["فائدة", "ربح"]
    assert all(
        item["confirmed"] is True and item["status"] == "confirmed" for item in only
    )
    assert confirmed_only(items) == []
    assert (
        confirmed_only(
            [
                {"label": "no value", "value": None, "status": "confirmed", "confirmed": True},
                {"label": "not confirmed status", "value": 5, "status": "proposed", "confirmed": True},
            ]
        )
        == []
    )


def test_read_text_file_strips_bom(tmp_path):
    path = tmp_path / "user_notes.txt"
    path.write_bytes(b"\xef\xbb\xbf" + "النسبة: 12.5%\n".encode("utf-8"))
    assert read_text_file(path) == "النسبة: 12.5%\n"
