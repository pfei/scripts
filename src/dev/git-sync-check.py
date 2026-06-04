#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path


def is_git_repo(path: Path) -> bool:
    return (path / ".git").exists()


def check_repo(repo_path: Path):
    print(f"--> checking {repo_path.name}...")

    # Fetch updates silently
    subprocess.run(
        ["git", "-C", str(repo_path), "fetch"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        # Get commit hashes
        local = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "@"], text=True
        ).strip()
        remote = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "@{u}"], text=True
        ).strip()
        base = subprocess.check_output(
            ["git", "-C", str(repo_path), "merge-base", "@", "@{u}"], text=True
        ).strip()

        if local != remote:
            if local == base:
                print(f"🔹 {repo_path.name: <20} : Needs PULL")
            elif remote == base:
                print(f"🔺 {repo_path.name: <20} : Needs PUSH")
            else:
                print(f"⚠️ {repo_path.name: <20} : DIVERGED")

    except subprocess.CalledProcessError:
        # Notify if the repository has no upstream branch configured
        print(f"❓ {repo_path.name: <20} : No upstream branch")


def main():
    # Use provided path or default to current directory
    target_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    if not target_dir.is_dir():
        print(f"Error: {target_dir} is not a valid directory.")
        sys.exit(1)

    print(f"🚀 Scanning {target_dir} for outdated repositories...\n")

    for entry in sorted(target_dir.iterdir()):
        if entry.is_dir() and is_git_repo(entry):
            check_repo(entry)

    print("\n✅ Scan complete.")


if __name__ == "__main__":
    main()
