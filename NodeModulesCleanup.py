#!/usr/bin/env python3
"""
Locate node_modules directories whose files are not newer than a given cutoff date.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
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


def directory_status(directory: str, cutoff: date) -> tuple[bool, date | None]:
    """
    Return (has_newer_file, newest_file_date) for directory.
    """
    newest: date | None = None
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
            if newest is None or file_date > newest:
                newest = file_date
            if file_date > cutoff:
                return True, newest
    return False, newest


def format_date(value: date | None) -> str:
    if value is None:
        return "No files found"
    return value.strftime("%m/%d/%Y")


def prompt_for_delete(directory: str) -> bool:
    while True:
        response = input("Delete this directory (y/n): ").strip().lower()
        if response in {"y", "yes"}:
            return True
        if response in {"n", "no", ""}:
            return False
        print("Please respond with 'y' or 'n'.")


def delete_directory_fast(path: Path) -> bool:
    if not path.exists():
        print("Directory already deleted.")
        return True

    if os.name == "nt":
        result = subprocess.run(
            ["cmd", "/c", "rd", "/s", "/q", str(path)],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return True
        print(
            f"Fast delete failed (falling back to shutil.rmtree): {result.stderr.strip()}",
            file=sys.stderr,
        )

    try:
        shutil.rmtree(path)
        return True
    except Exception as exc:  # pylint: disable=broad-except
        print(f"Failed to delete {path}: {exc}", file=sys.stderr)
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
        has_newer, newest_date = directory_status(node_modules_dir, args.date)
        if has_newer:
            continue

        print(node_modules_dir)
        print(f"  Newest file date: {format_date(newest_date)}")

        if prompt_for_delete(node_modules_dir):
            if delete_directory_fast(Path(node_modules_dir)):
                print("  Deleted.\n")
            else:
                print("  Failed to delete.\n")
        else:
            print("  Skipped.\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
