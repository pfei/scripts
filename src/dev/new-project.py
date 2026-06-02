#!/usr/bin/env python3
"""
Scaffold a new Python project with:
- uv + src layout
- helix local config (jedi pointing to .venv)
- pre-commit hooks (ruff + mypy + pytest)
- .gitignore
"""

import argparse
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print(f"  $ {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        print(f"[ERROR] command failed: {' '.join(cmd)}")
        sys.exit(1)


def scaffold(name: str, dest: Path) -> None:
    project_dir = dest / name

    if project_dir.exists():
        print(f"[ERROR] {project_dir} already exists")
        sys.exit(1)

    print(f"\n── Creating project {name} in {dest} ──\n")

    # 1. uv init with src layout
    run(["uv", "init", "--lib", name], cwd=dest)

    # 2. Dev dependencies
    dev_deps = [
        "pytest",
        "ruff",
        "mypy",
        "jedi-language-server",
        "pre-commit",
    ]
    run(["uv", "add", "--dev"] + dev_deps, cwd=project_dir)

    # 3. .helix/languages.toml
    helix_dir = project_dir / ".helix"
    helix_dir.mkdir()
    venv_jedi = project_dir / ".venv" / "bin" / "jedi-language-server"
    (helix_dir / "languages.toml").write_text(
        f"""\
[language-server.jedi-language-server]
command = "{venv_jedi}"
args = []

[language-server.jedi-language-server.config]
workspace.environmentPath = "{project_dir}/.venv"

[[language]]
name = "python"
language-servers = ["ruff", "jedi-language-server"]
""",
        encoding="utf-8",
    )

    # 4. .pre-commit-config.yaml
    (project_dir / ".pre-commit-config.yaml").write_text(
        """\
repos:
  - repo: local
    hooks:
      - id: ruff-check
        name: Ruff Check
        entry: uv run ruff check .
        language: system
        pass_filenames: false
        stages: [pre-commit]
      - id: ci-check
        name: Run Full CI (Lint, Type, Test)
        entry: bash -c "uv run ruff check . && uv run mypy . && uv run pytest -m 'not live'"
        language: system
        pass_filenames: false
        stages: [pre-push]
""",
        encoding="utf-8",
    )

    # 5. Install pre-commit hooks
    run(
        ["uv", "run", "pre-commit", "install", "--hook-type", "pre-commit"],
        cwd=project_dir,
    )
    run(
        ["uv", "run", "pre-commit", "install", "--hook-type", "pre-push"],
        cwd=project_dir,
    )

    # 6. pyproject.toml — add mypy and ruff config
    pyproject = project_dir / "pyproject.toml"
    with pyproject.open("a", encoding="utf-8") as f:
        f.write(
            """
[tool.ruff]
line-length = 88
src = ["src"]

[tool.ruff.lint]
select = ["E", "F", "I"]

[tool.ruff.lint.isort]
known-first-party = ["{name}"]

[tool.mypy]
python_version = "3.13"
strict = true
ignore_missing_imports = true
mypy_path = "src"

[tool.pytest.ini_options]
pythonpath = ["src"]
markers = [
  "live: Real API integration tests that interact with external networks",
]
""".replace("{name}", name.replace("-", "_"))
        )

    print(f"""
── Done ──

  cd {project_dir}
  hx src/{name.replace("-", "_")}/__init__.py

Structure:
  src/{name.replace("-", "_")}/    ← your code
  tests/                         ← pytest
  .helix/languages.toml          ← jedi points to .venv
  .pre-commit-config.yaml        ← ruff (commit) + mypy+pytest (push)
""")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold a new uv Python project")
    parser.add_argument("name", help="Project name (e.g. my-project)")
    parser.add_argument(
        "--dest",
        default=".",
        help="Parent directory (default: current directory)",
    )
    args = parser.parse_args()
    scaffold(args.name, Path(args.dest).resolve())


if __name__ == "__main__":
    main()
