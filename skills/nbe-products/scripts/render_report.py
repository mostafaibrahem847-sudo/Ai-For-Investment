#!/usr/bin/env python3
"""CLI: validate report.json and render the Arabic PDF report.

Status: written, not tested (2026-12-23).

Usage:
    python scripts/render_report.py --data report.json --out report.pdf
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ai4i.report import ReportRenderError, render_report_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate report.json and render the Arabic PDF report."
    )
    parser.add_argument("--data", required=True, help="path to report.json")
    parser.add_argument("--out", required=True, help="path for the generated PDF")
    args = parser.parse_args(argv)
    try:
        output = render_report_file(args.data, args.out)
    except (ValueError, OSError, ReportRenderError) as exc:
        print(f"Report render failed: {exc}", file=sys.stderr)
        return 1
    print(f"Report written: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
