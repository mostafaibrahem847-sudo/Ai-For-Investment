#!/usr/bin/env python3
"""CLI: build one report output folder with interactive HTML, PDF, data, manifest.

Status: pytest passing (2026-12-26); report folder built and HTML viewed in Chrome.

Usage:
    python scripts/build_report.py --data report.json --workspace <workspace> [--manifest manifest.csv] [--name name]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ai4i.report_package import ReportPackageError, build_report_package
from ai4i.validate import ValidationError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a report folder with HTML, PDF, report.json, and manifest.csv."
    )
    parser.add_argument("--data", required=True, help="path to report.json")
    parser.add_argument(
        "--workspace",
        help="report workspace outside the repository (default: AI4I_WORKSPACE or ~/.ai4i/reports)",
    )
    parser.add_argument("--manifest", help="optional manifest.csv to copy into the folder")
    parser.add_argument("--name", help="optional report name used in the folder name")
    args = parser.parse_args(argv)
    try:
        folder = build_report_package(
            args.data,
            args.workspace,
            manifest_path=args.manifest,
            name=args.name,
        )
    except (ValueError, OSError, ValidationError, ReportPackageError) as exc:
        print(f"Report package failed: {exc}", file=sys.stderr)
        return 1
    slug = folder.name
    print(f"Report folder: {folder}")
    print(f"HTML: {folder / 'html' / 'index.html'}")
    print(f"PDF: {folder / 'pdf' / (slug + '.pdf')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
