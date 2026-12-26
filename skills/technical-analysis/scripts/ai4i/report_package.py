"""Build one report output folder outside the repository.

Status: pytest passing (2026-12-26); HTML report folder built and viewed in Chrome.

Folder layout:
    <workspace>/<report-name-date>/
        report.json
        manifest.csv
        html/index.html   (self-contained interactive offline HTML)
        pdf/<report-name-date>.pdf
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any, Callable

from ai4i import manifest, report
from ai4i.validate import ValidationError

ILLEGAL_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f؟،؛«»]')
SPACE_RUNS = re.compile(r"[\s\-_]+")
MAX_SLUG_CHARS = 80


class ReportPackageError(RuntimeError):
    """Raised when the workspace is unsafe or the package cannot be built."""


def default_workspace() -> Path:
    """Default report workspace outside the repository."""
    return Path.home() / ".ai4i" / "reports"


def inside_git_repo(path: Path) -> bool:
    """Return True when path is inside a git working tree."""
    for candidate in (path, *path.parents):
        if (candidate / ".git").exists():
            return True
    return False


def resolve_workspace(workspace: str | Path | None = None) -> Path:
    """Resolve explicit workspace, AI4I_WORKSPACE, or the default; refuse git repos."""
    raw: str | Path = (
        workspace
        if workspace is not None and str(workspace).strip()
        else os.environ.get("AI4I_WORKSPACE") or default_workspace()
    )
    path = Path(raw).expanduser().resolve()
    if inside_git_repo(path):
        raise ReportPackageError(
            f"report workspace must be outside any git repository: {path}"
        )
    return path


def report_slug(title: str, as_of: str, name: str | None = None) -> str:
    """Return a safe folder name '<report-name>-<as_of>'."""
    raw = name if name is not None and str(name).strip() else title
    cleaned = ILLEGAL_NAME_CHARS.sub(" ", str(raw))
    cleaned = SPACE_RUNS.sub("-", cleaned).strip(".- ")
    cleaned = cleaned[:MAX_SLUG_CHARS].rstrip(".- ")
    if not cleaned:
        raise ReportPackageError("report name is empty after cleaning")
    suffix = f"-{as_of}"
    return cleaned if cleaned.endswith(suffix) else cleaned + suffix


def build_report_package(
    data_path: str | Path,
    workspace: str | Path | None = None,
    *,
    manifest_path: str | Path | None = None,
    name: str | None = None,
    render_pdf_func: Callable[[Any, str | Path], Path] | None = None,
) -> Path:
    """Create <workspace>/<report-name-date>/ with data, manifest, HTML, and PDF."""
    source = Path(data_path).expanduser().resolve()
    payload = report.load_report_file(source)
    report.validate_document(payload)
    workspace_path = resolve_workspace(workspace)
    slug = report_slug(payload["title"], payload["as_of"], name)
    folder = (workspace_path / slug).resolve()
    try:
        folder.relative_to(workspace_path)
    except ValueError as exc:
        raise ReportPackageError(f"report folder escapes workspace: {folder}") from exc

    rows: list[dict[str, str]] = []
    if manifest_path is not None:
        rows = manifest.read_manifest_csv(Path(manifest_path).expanduser().resolve())

    folder.mkdir(parents=True, exist_ok=True)
    (folder / "html").mkdir(exist_ok=True)
    (folder / "pdf").mkdir(exist_ok=True)

    target_data = folder / "report.json"
    if source != target_data.resolve():
        shutil.copyfile(source, target_data)
    manifest.write_manifest_csv(rows, folder / "manifest.csv")
    (folder / "html" / "index.html").write_text(
        report.render_interactive_html(payload), encoding="utf-8"
    )
    pdf_path = folder / "pdf" / f"{slug}.pdf"
    renderer = render_pdf_func or report.render_pdf
    try:
        renderer(payload, pdf_path)
    except Exception as exc:
        raise ReportPackageError(
            f"HTML and data are in {folder}, but the PDF was not written: {exc}"
        ) from exc
    return folder
