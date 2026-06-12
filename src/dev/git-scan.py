#!/usr/bin/env python3
# Description: Scans a git repository (full history + working tree) for
#              leaked secrets and credentials before making it public.
#              Thin Python wrapper around the 'gitleaks' binary.
# Usage: ./git-scan.py [path-to-repo]
#
# Requires: gitleaks (https://github.com/gitleaks/gitleaks)

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def check_dependency():
    if shutil.which("gitleaks") is None:
        print(
            "❌ Missing dependency: 'gitleaks' is not installed or not in PATH.\n"
            "   See: https://github.com/gitleaks/gitleaks#installing",
            file=sys.stderr,
        )
        sys.exit(1)


def run_gitleaks(repo: Path, report_path: Path) -> int:
    """
    Run gitleaks against the full git history (detect mode).
    Returns the gitleaks exit code (0 = clean, 1 = leaks found).
    """
    cmd = [
        "gitleaks",
        "detect",
        "--source",
        str(repo),
        "--report-format",
        "json",
        "--report-path",
        str(report_path),
        "--redact",  # redact secret values in the report/output
        "-v",
    ]
    result = subprocess.run(cmd, cwd=repo)
    return result.returncode


def print_findings(report_path: Path):
    if not report_path.exists() or report_path.stat().st_size == 0:
        return

    try:
        findings = json.loads(report_path.read_text())
    except json.JSONDecodeError:
        print("⚠️  Could not parse gitleaks report.")
        return

    if not findings:
        return

    print(f"\n⚠️  {len(findings)} potential secret(s) found:\n")
    for f in findings:
        print(f"- Rule:    {f.get('RuleID')}")
        print(f"  File:    {f.get('File')}")
        print(f"  Commit:  {f.get('Commit', '')[:10]}")
        print(f"  Line:    {f.get('StartLine')}")
        print(f"  Match:   {f.get('Match')}")
        print()


def main():
    check_dependency()

    repo = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not (repo / ".git").exists():
        print(f"❌ {repo} is not a git repository.", file=sys.stderr)
        sys.exit(1)

    print(f"📦 Repository: {repo}")
    print("🔍 Scanning full git history + working tree with gitleaks...\n")

    with tempfile.TemporaryDirectory() as tmpdir:
        report_path = Path(tmpdir) / "gitleaks-report.json"
        exit_code = run_gitleaks(repo, report_path)

        print("\n" + "=" * 60)
        if exit_code == 0:
            print("✅ No secrets detected across history or working tree.")
        else:
            print_findings(report_path)
            print(
                "⚠️  Potential issues found. Review the output above.\n"
                "If a real secret is found in history, deleting the file in a new\n"
                "commit is NOT enough — rewrite history with 'git filter-repo'\n"
                "and revoke/rotate the exposed credential immediately."
            )

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
