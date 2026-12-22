"""Tests for source manifest building, provenance prompts, and CSV storage.

Status: written, not tested (2026-12-23).
"""

from __future__ import annotations

import pytest

from ai4i.manifest import (
    MANIFEST_COLUMNS,
    ManifestError,
    build_manifest,
    infer_file_type,
    missing_provenance,
    read_manifest_csv,
    set_provenance,
    write_manifest_csv,
)


def test_infer_file_type_from_extension():
    assert infer_file_type("report.PDF") == "pdf"
    assert infer_file_type("scan.jpeg") == "image"
    assert infer_file_type("photo.PNG") == "image"
    assert infer_file_type("prices.CSV") == "csv"
    assert infer_file_type("export.tsv") == "csv"
    assert infer_file_type("notes.md") == "text"
    assert infer_file_type("data.json") == "text"
    assert infer_file_type("sheet.xlsx") == "other"
    assert infer_file_type("no_extension") == "other"


def test_build_manifest_assigns_ids_and_leaves_unknown_provenance_blank():
    rows = build_manifest(
        [
            {
                "file_name": " NBE-funds.pdf ",
                "title": " NBE funds ",
                "notes": " user upload ",
            },
            {
                "file_name": "egx33.csv",
                "file_type": "custom",
                "url": "https://www.egx.com.eg/en/EGX33.aspx",
                "accessed": "2026-12-22",
            },
        ]
    )
    assert rows[0] == {
        "id": "S1",
        "file_name": "NBE-funds.pdf",
        "file_type": "pdf",
        "title": "NBE funds",
        "url": "",
        "accessed": "",
        "notes": "user upload",
    }
    assert rows[1] == {
        "id": "S2",
        "file_name": "egx33.csv",
        "file_type": "custom",
        "title": "",
        "url": "https://www.egx.com.eg/en/EGX33.aspx",
        "accessed": "2026-12-22",
        "notes": "",
    }
    assert build_manifest([]) == []


def test_build_manifest_rejects_bad_rows_and_provenance():
    with pytest.raises(ManifestError) as excinfo:
        build_manifest(["not a row"])
    assert str(excinfo.value) == "files[0] must be an object"

    with pytest.raises(ManifestError) as excinfo:
        build_manifest([{"file_name": "a.pdf"}, {"file_name": "  "}])
    assert str(excinfo.value) == "files[1].file_name is required"

    with pytest.raises(ManifestError) as excinfo:
        build_manifest([{"file_name": "a.pdf", "url": "egx.com.eg"}])
    assert str(excinfo.value) == "S1.url must be a full http(s) link"

    with pytest.raises(ManifestError) as excinfo:
        build_manifest([{"file_name": "a.pdf", "accessed": "22/12/2026"}])
    assert str(excinfo.value) == "S1.accessed must be a YYYY-MM-DD date"


def test_missing_provenance_lists_only_incomplete_rows():
    rows = [
        {
            "id": "S1",
            "file_name": "a.pdf",
            "url": "https://www.cbe.org.eg/a",
            "accessed": "2026-12-22",
        },
        {"id": "S2", "file_name": "b.pdf", "url": "", "accessed": "2026-12-22"},
        {"id": "S3", "file_name": "c.pdf", "url": "https://www.cbe.org.eg/c", "accessed": " "},
        {"id": "S4", "file_name": "d.pdf", "url": None, "accessed": None},
    ]
    assert missing_provenance(rows) == [
        {"id": "S2", "file_name": "b.pdf", "missing": ["url"]},
        {"id": "S3", "file_name": "c.pdf", "missing": ["accessed"]},
        {"id": "S4", "file_name": "d.pdf", "missing": ["url", "accessed"]},
    ]
    assert missing_provenance([]) == []


def test_set_provenance_fills_only_requested_fields_without_mutating_input():
    rows = build_manifest([{"file_name": "a.pdf"}, {"file_name": "b.txt"}])

    with_url = set_provenance(
        rows, "S1", url="https://www.cbe.org.eg/en/page"
    )
    assert with_url[0]["url"] == "https://www.cbe.org.eg/en/page"
    assert with_url[0]["accessed"] == ""
    assert with_url[1] == rows[1]
    assert rows[0]["url"] == ""
    assert rows[0]["accessed"] == ""

    with_both = set_provenance(
        rows,
        "S1",
        url="https://www.cbe.org.eg/en/page",
        accessed="2026-12-22",
    )
    assert with_both[0] == {
        **rows[0],
        "url": "https://www.cbe.org.eg/en/page",
        "accessed": "2026-12-22",
    }

    with_url_already = build_manifest(
        [{"file_name": "a.pdf", "url": "https://www.cbe.org.eg/a"}]
    )
    updated = set_provenance(with_url_already, "S1", accessed="2026-12-22")
    assert updated[0]["url"] == "https://www.cbe.org.eg/a"
    assert updated[0]["accessed"] == "2026-12-22"


def test_set_provenance_rejects_missing_arguments_unknown_id_and_bad_values():
    rows = build_manifest([{"file_name": "a.pdf"}])

    with pytest.raises(ManifestError) as excinfo:
        set_provenance(rows, "S1")
    assert str(excinfo.value) == "provide url and/or accessed"

    with pytest.raises(ManifestError) as excinfo:
        set_provenance(rows, "S9", url="https://www.cbe.org.eg/a")
    assert str(excinfo.value) == "source id 'S9' not found"

    with pytest.raises(ManifestError) as excinfo:
        set_provenance(rows, "S1", url="not a link")
    assert str(excinfo.value) == "S1.url must be a full http(s) link"

    with pytest.raises(ManifestError) as excinfo:
        set_provenance(rows, "S1", accessed="22-12-2026")
    assert str(excinfo.value) == "S1.accessed must be a YYYY-MM-DD date"


def test_manifest_csv_roundtrip_keeps_arabic_and_writes_bom(tmp_path):
    rows = build_manifest(
        [
            {
                "file_name": "تقرير-البنك-المركزي.pdf",
                "title": "تقرير التضخم",
                "url": "https://www.cbe.org.eg/ar/page",
                "accessed": "2026-12-22",
                "notes": "ملف من المستخدم",
            },
            {"file_name": "notes.txt"},
        ]
    )
    target = tmp_path / "out" / "manifest.csv"
    write_manifest_csv(rows, target)

    raw = target.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    header = target.read_text(encoding="utf-8-sig").splitlines()[0]
    assert header == "id,file_name,file_type,title,url,accessed,notes"
    assert read_manifest_csv(target) == rows


def test_read_manifest_csv_rejects_empty_or_incomplete_files(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(ManifestError) as excinfo:
        read_manifest_csv(empty)
    assert str(excinfo.value) == "manifest.csv is empty"

    partial = tmp_path / "partial.csv"
    partial.write_text("id,file_name\nS1,a.pdf\n", encoding="utf-8-sig")
    with pytest.raises(ManifestError) as excinfo:
        read_manifest_csv(partial)
    assert str(excinfo.value) == (
        "manifest.csv missing columns: file_type, title, url, accessed, notes"
    )


def test_manifest_columns_are_stable():
    assert MANIFEST_COLUMNS == [
        "id",
        "file_name",
        "file_type",
        "title",
        "url",
        "accessed",
        "notes",
    ]
