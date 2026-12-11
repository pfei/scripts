#!/usr/bin/env python3
"""Send stdin code selection to an IPython tmux pane in a manimgl-* repo."""

import os
import re
import subprocess
import sys

PYTHON_COMMANDS = {"ipython", "python", "python3", "uv"}
MANIMGL_PATH_RE = re.compile(r"(^|/)manimgl-[^/]+(/|$)")


def find_pane() -> str | None:
    proc = subprocess.run(
        [
            "tmux",
            "list-panes",
            "-a",
            "-F",
            "#{pane_id}\t#{pane_current_command}\t#{pane_current_path}\t#{pane_title}",
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    candidates: list[tuple[str, str]] = []
    for line in proc.stdout.splitlines():
        parts = line.split("\t", maxsplit=3)
        if len(parts) != 4:
            continue
        pane_id, cmd, path, title = parts
        is_python = cmd in PYTHON_COMMANDS or "ipython" in title.lower()
        if is_python and MANIMGL_PATH_RE.search(path):
            candidates.append((pane_id, path))

    cwd = os.getcwd()
    for pane_id, path in candidates:
        if path == cwd or path.startswith(cwd.rstrip("/") + "/"):
            return pane_id

    if candidates:
        return candidates[0][0]

    return None


def send_to_ipython(pane_id: str, code: str) -> None:
    subprocess.run(
        ["tmux", "load-buffer", "-"],
        input=code,
        text=True,
        check=True,
    )
    subprocess.run(
        ["tmux", "paste-buffer", "-p", "-t", pane_id],
        check=True,
    )
    subprocess.run(
        ["tmux", "send-keys", "-t", pane_id, "Enter"],
        check=True,
    )


def main() -> int:
    pane_id = find_pane()
    if not pane_id:
        print(
            "No matching IPython tmux pane found for a manimgl-* directory.",
            file=sys.stderr,
        )
        return 1

    code = sys.stdin.read()
    if not code.strip():
        return 0

    send_to_ipython(pane_id, code)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
