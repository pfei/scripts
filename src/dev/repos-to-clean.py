#!/usr/bin/env python3
"""List immediate subdirectories that are dirty Git worktrees."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def is_git_worktree(path: Path) -> bool:
    """Return True if path is inside a Git work tree."""
    result = subprocess.run(
        ["git", "-C", str(path), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and result.stdout.strip() == "true"


def get_porcelain_status(path: Path) -> str:
    """Return `git status --short` output for path."""
    result = subprocess.run(
        ["git", "-C", str(path), "status", "--short"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.rstrip("\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Show subdirectories containing uncommitted Git changes."
    )
    parser.add_argument(
        "target",
        nargs="?",
        default=".",
        help="Target parent directory (default: current directory).",
    )
    args = parser.parse_args()

    target = Path(args.target)
    if not target.is_dir():
        print(f"Error: not a directory: {target}", file=sys.stderr)
        return 1

    for entry in sorted(target.iterdir()):
        if not entry.is_dir():
            continue
        if is_git_worktree(entry):
            status = get_porcelain_status(entry)
            if status:
                print(f"=== {entry} ===")
                print(status)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
