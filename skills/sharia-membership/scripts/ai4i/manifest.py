"""Source manifest helpers.

Status: written, not tested (2026-12-23).

The core builds manifest.csv; the skill asks the user only for provenance
that cannot be inferred from the supplied file.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable

from ai4i.validate import is_http_url, is_iso_date

MANIFEST_COLUMNS = [
    "id",
    "file_name",
    "file_type",
    "title",
    "url",
    "accessed",
    "notes",
]


class ManifestError(ValueError):
    """Raised when manifest data is invalid."""


def infer_file_type(file_name: str) -> str:
    """Infer a coarse file type from the file extension."""
    suffix = Path(file_name).suffix.lower()
    if suffix == ".pdf":
        return "pdf"
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"}:
        return "image"
    if suffix in {".csv", ".tsv"}:
        return "csv"
    if suffix in {".txt", ".md", ".json"}:
        return "text"
    return "other"


def _clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _check_provenance(url: str, accessed: str, where: str) -> None:
    if url and not is_http_url(url):
        raise ManifestError(f"{where}.url must be a full http(s) link")
    if accessed and not is_iso_date(accessed):
        raise ManifestError(f"{where}.accessed must be a YYYY-MM-DD date")


def build_manifest(files: Iterable[Any]) -> list[dict[str, str]]:
    """Assign S1.. ids and keep unknown url/accessed blank for the skill to ask."""
    rows: list[dict[str, str]] = []
    for index, raw in enumerate(files, start=1):
        if not isinstance(raw, dict):
            raise ManifestError(f"files[{index - 1}] must be an object")
        file_name = _clean(raw.get("file_name"))
        if not file_name:
            raise ManifestError(f"files[{index - 1}].file_name is required")
        row_id = f"S{index}"
        file_type = _clean(raw.get("file_type")) or infer_file_type(file_name)
        title = _clean(raw.get("title"))
        url = _clean(raw.get("url"))
        accessed = _clean(raw.get("accessed"))
        notes = _clean(raw.get("notes"))
        _check_provenance(url, accessed, row_id)
        rows.append(
            {
                "id": row_id,
                "file_name": file_name,
                "file_type": file_type,
                "title": title,
                "url": url,
                "accessed": accessed,
                "notes": notes,
            }
        )
    return rows


def missing_provenance(rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return only the rows still missing url and/or accessed."""
    missing: list[dict[str, Any]] = []
    for row in rows:
        fields: list[str] = []
        if not _clean(row.get("url")):
            fields.append("url")
        if not _clean(row.get("accessed")):
            fields.append("accessed")
        if fields:
            missing.append(
                {
                    "id": _clean(row.get("id")),
                    "file_name": _clean(row.get("file_name")),
                    "missing": fields,
                }
            )
    return missing


def set_provenance(
    rows: Iterable[dict[str, Any]],
    source_id: str,
    *,
    url: str | None = None,
    accessed: str | None = None,
) -> list[dict[str, str]]:
    """Return new rows with url and/or accessed filled for one source id."""
    if url is None and accessed is None:
        raise ManifestError("provide url and/or accessed")
    updated = [dict(row) for row in rows]
    matches = [row for row in updated if _clean(row.get("id")) == source_id]
    if len(matches) != 1:
        raise ManifestError(f"source id '{source_id}' not found")
    row = matches[0]
    new_url = _clean(row.get("url")) if url is None else _clean(url)
    new_accessed = _clean(row.get("accessed")) if accessed is None else _clean(accessed)
    _check_provenance(new_url, new_accessed, source_id)
    row["url"] = new_url
    row["accessed"] = new_accessed
    return [
        {column: _clean(item.get(column)) for column in MANIFEST_COLUMNS}
        for item in updated
    ]


def write_manifest_csv(rows: Iterable[dict[str, Any]], path: str | Path) -> None:
    """Write manifest.csv as UTF-8 with BOM so Excel shows Arabic correctly."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: _clean(row.get(column)) for column in MANIFEST_COLUMNS})


def read_manifest_csv(path: str | Path) -> list[dict[str, str]]:
    """Read manifest.csv back into rows."""
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ManifestError("manifest.csv is empty")
        missing = [column for column in MANIFEST_COLUMNS if column not in reader.fieldnames]
        if missing:
            raise ManifestError("manifest.csv missing columns: " + ", ".join(missing))
        return [
            {column: _clean(row.get(column)) for column in MANIFEST_COLUMNS}
            for row in reader
        ]
