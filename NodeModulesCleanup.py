#!/usr/bin/env python3
"""
Locate node_modules directories whose files are not newer than a given cutoff date.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, date
from pathlib import Path
from typing import Iterable


def parse_date(value: str) -> date:
    """Parse MM/DD/YYYY into a date object."""
    try:
        return datetime.strptime(value, "%m/%d/%Y").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"Invalid date '{value}'. Expected format MM/DD/YYYY."
        ) from exc


def iter_node_modules(root: Path) -> Iterable[str]:
    """
    Yield absolute paths for top-level node_modules directories under root.

    A directory qualifies as top-level if its own parent is not named node_modules.
    """
    for dirpath, dirnames, _ in os.walk(root):
        if os.path.basename(dirpath).lower() == "node_modules":
            yield dirpath
            dirnames[:] = []  # stop descending so nested node_modules are ignored


def directory_has_newer_file(directory: str, cutoff: date) -> bool:
    """
    Return True if any file inside directory has a modification date newer than cutoff.
    """
    for dirpath, _, filenames in os.walk(directory):
        for name in filenames:
            file_path = os.path.join(dirpath, name)
            try:
                mtime = os.path.getmtime(file_path)
            except OSError as exc:
                print(
                    f"Warning: unable to read '{file_path}': {exc}",
                    file=sys.stderr,
                )
                continue

            file_date = datetime.fromtimestamp(mtime).date()
            if file_date > cutoff:
                return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stream paths to node_modules directories that do not contain "
            "any files newer than the provided date."
        )
    )
    parser.add_argument(
        "root",
        type=Path,
        help="Root directory to scan.",
    )
    parser.add_argument(
        "date",
        type=parse_date,
        help='Cutoff date in MM/DD/YYYY format (example: "11/12/2025").',
    )
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    if not root.is_dir():
        print(f"Root directory '{root}' does not exist or is not a directory.", file=sys.stderr)
        return 1

    for node_modules_dir in iter_node_modules(root):
        if not directory_has_newer_file(node_modules_dir, args.date):
            print(node_modules_dir, flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
