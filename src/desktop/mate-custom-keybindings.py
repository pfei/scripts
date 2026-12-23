#!/usr/bin/env python3
"""List custom MATE Desktop keybindings with ANSI colors."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass

DCONF_PATH = "/org/mate/desktop/keybindings/"
SECTION_RE = re.compile(r"^\[([^\]]+)\]$")


@dataclass
class Keybinding:
    section: str
    name: str
    action: str
    binding: str


def use_color(force_color: bool) -> bool:
    if force_color:
        return True
    if os.environ.get("NO_COLOR"):
        return False
    return sys.stdout.isatty()


def paint(text: str, code: str, enabled: bool) -> str:
    if not enabled:
        return text
    return f"\033[{code}m{text}\033[0m"


def dump_keybindings(path: str = DCONF_PATH) -> list[Keybinding]:
    try:
        proc = subprocess.run(
            ["dconf", "dump", path],
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError:
        print("dconf introuvable (installer dconf-cli).", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        msg = exc.stderr.strip() or f"dconf exit {exc.returncode}"
        print(f"Erreur dconf : {msg}", file=sys.stderr)
        sys.exit(exc.returncode)

    entries: dict[str, dict[str, str]] = {}
    current: str | None = None

    for raw_line in proc.stdout.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = SECTION_RE.match(line)
        if match:
            current = match.group(1)
            entries.setdefault(current, {})
            continue
        if current is not None and "=" in line:
            key, val = line.split("=", 1)
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            entries[current][key.strip()] = val

    result: list[Keybinding] = []
    for section, data in entries.items():
        result.append(
            Keybinding(
                section=section,
                name=data.get("name", ""),
                action=data.get("action", ""),
                binding=data.get("binding", ""),
            )
        )
    return result


def matches(kb: Keybinding, needle: str) -> bool:
    haystack = f"{kb.section} {kb.name} {kb.action} {kb.binding}".lower()
    return needle.lower() in haystack


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Affiche les raccourcis personnalisés MATE Desktop."
    )
    parser.add_argument(
        "filter",
        nargs="?",
        help="Filtre insensible à la casse (ex. touchpad, kitty, comma)",
    )
    parser.add_argument(
        "--color",
        action="store_true",
        help="Force les couleurs ANSI même hors TTY",
    )
    args = parser.parse_args()

    color = use_color(args.color)
    items = [
        kb for kb in dump_keybindings() if not args.filter or matches(kb, args.filter)
    ]

    if not items:
        msg = (
            f"Aucun raccourci trouvé pour « {args.filter} »."
            if args.filter
            else "Aucun raccourci personnalisé."
        )
        print(paint(msg, "33", color))
        return 0

    for kb in items:
        header = paint(f"[{kb.section}]", "1;36", color)
        name = paint(kb.name or "(sans nom)", "1;32", color)
        binding = paint(kb.binding or "(non défini)", "1;33", color)
        action = paint(kb.action or "(aucune commande)", "37", color)
        print(f"{header} {name}")
        print(f"  touche : {binding}")
        print(f"  action : {action}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
