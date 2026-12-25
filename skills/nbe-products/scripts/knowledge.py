#!/usr/bin/env python3
"""CLI: build, search, and show a local Markdown knowledge library.

Status: pytest passing with synthetic books only (2026-12-25); live agent behavior not tested.

Usage:
    python scripts/knowledge.py build [--library DIR]
    python scripts/knowledge.py build-notes
    python scripts/knowledge.py search "الفائدة المركبة" [--library DIR]
    python scripts/knowledge.py show return --section 0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ai4i.knowledge import (  # noqa: E402
    KnowledgeError,
    build,
    build_notes,
    search,
    show,
)


def _print_json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        description="Build and search a local Markdown knowledge library."
    )
    commands = parser.add_subparsers(dest="command", required=True)

    build_parser = commands.add_parser("build", help="build the user library index")
    build_parser.add_argument("--library", help="library directory override")

    commands.add_parser(
        "build-notes", help="rebuild the shipped concept-notes index (maintenance)"
    )

    search_parser = commands.add_parser("search", help="search notes and library")
    search_parser.add_argument("query", help="Arabic or English question")
    search_parser.add_argument("--library", help="library directory override")
    search_parser.add_argument("--limit", type=int, default=5, help="max results (up to 5)")

    show_parser = commands.add_parser("show", help="show one section from a book")
    show_parser.add_argument("book_id", help="book id from search results")
    show_parser.add_argument("--section", type=int, default=0, help="section index")
    show_parser.add_argument("--library", help="library directory override")
    show_parser.add_argument("--origin", choices=("notes", "library"))

    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            print(f"Index written: {build(args.library)}")
        elif args.command == "build-notes":
            print(f"Notes index written: {build_notes()}")
        elif args.command == "search":
            _print_json(search(args.query, args.library, limit=args.limit))
        else:
            _print_json(
                show(
                    args.book_id,
                    args.section,
                    args.library,
                    origin=args.origin,
                )
            )
    except (KnowledgeError, OSError, ValueError) as exc:
        print(f"Knowledge error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
