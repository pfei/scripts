#!/usr/bin/env python3
import fnmatch
import mimetypes
import os
import sys
from pathlib import Path

DEFAULT_IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    ".uv-cache",
    ".ruff_cache",
    ".pytest_cache",
    ".mypy_cache",
    "__pycache__",
    "data",
    "node_modules",
    "dist",
    "build",
    "out",
    "release",
    "coverage",
    ".nyc_output",
    ".next",
    ".turbo",
    ".swc",
    ".cache",
    ".parcel-cache",
    ".vite",
    ".vitest",
    "tmp-doc",
}

SKIP_FILENAMES = {
    "uv.lock",
    "poetry.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "bun.lock",
    "bun.lockb",
}

SECRET_FILENAMES = {
    ".env",
    ".env.local",
    ".env.development.local",
    ".env.test.local",
    ".env.production.local",
    "id_rsa",
    "id_ed25519",
}

SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".crt", ".der")

BINARY_OR_ARTIFACT_EXTENSIONS = {
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".webp",
    ".woff",
    ".woff2",
    ".ttf",
    ".eot",
    ".mp3",
    ".wav",
    ".ogg",
    ".flac",
    ".mp4",
    ".webm",
    ".map",
    ".tsbuildinfo",
    ".ipynb",
    ".csv",
    ".tsv",
    ".sqlite",
    ".db",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
}

BLOCKED_SUFFIX_COMPOUNDS = (".min.js", ".min.css", ".d.ts.map", ".js.map")

TEXT_FILENAMES = {
    ".zshrc",
    ".tmux.conf",
    ".bashrc",
    ".vimrc",
    "aliases.zsh",
    "functions.zsh",
}

TEXT_EXTENSIONS = {".conf", ".sh", ".zsh", ".ts", ".tsx", ".mts", ".cts"}

MAX_FILE_BYTES = 1024 * 1024
MAX_SOURCE_BYTES = 5 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024


def load_gitignore_rules(root: Path) -> tuple[set[str], list[str], set[str]]:
    dir_rules = set(DEFAULT_IGNORE_DIRS)
    glob_rules: list[str] = []
    negated_glob_rules: set[str] = set()

    gitignore = root / ".gitignore"
    if gitignore.is_file():
        for raw_line in gitignore.read_text(
            encoding="utf-8", errors="replace"
        ).splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("!"):
                negated = line[1:].strip("/")
                if negated:
                    negated_glob_rules.add(negated)
                continue
            cleaned = line.strip("/")
            if not cleaned:
                continue
            if any(ch in cleaned for ch in "*?["):
                glob_rules.append(cleaned)
            else:
                dir_rules.add(cleaned)

    gitmodules = root / ".gitmodules"
    if gitmodules.is_file():
        for raw_line in gitmodules.read_text(
            encoding="utf-8", errors="replace"
        ).splitlines():
            if "path =" in raw_line:
                sub_path = raw_line.split("=", 1)[1].strip().strip("/")
                if sub_path:
                    dir_rules.add(sub_path)

    return dir_rules, glob_rules, negated_glob_rules


def _pattern_matches(rel_posix: str, name: str, pat: str) -> bool:
    candidates = [pat]
    if "**/" in pat:
        candidates.append(pat.replace("**/", ""))
    if pat.endswith("/**"):
        candidates.append(pat.removesuffix("/**"))

    for cand in candidates:
        if fnmatch.fnmatch(rel_posix, cand) or fnmatch.fnmatch(name, cand):
            return True
        if "/" not in cand and any(
            fnmatch.fnmatch(part, cand) for part in rel_posix.split("/")
        ):
            return True
    return False


def matches_glob(
    rel_posix: str,
    name: str,
    glob_rules: list[str],
    negated_glob_rules: set[str],
) -> bool:
    if not any(_pattern_matches(rel_posix, name, pat) for pat in glob_rules):
        return False
    if any(_pattern_matches(rel_posix, name, pat) for pat in negated_glob_rules):
        return False
    return True


def should_ignore_dir(
    rel_posix: str,
    dir_rules: set[str],
    glob_rules: list[str],
    negated_glob_rules: set[str],
) -> bool:
    name = rel_posix.split("/")[-1]
    if rel_posix in dir_rules or name in dir_rules:
        return True
    return matches_glob(rel_posix, name, glob_rules, negated_glob_rules)


def is_secret_file(path: Path) -> bool:
    name_lower = path.name.lower()
    if path.name in SECRET_FILENAMES or name_lower in SECRET_FILENAMES:
        return True
    if name_lower.startswith(".env.") and not name_lower.endswith(".example"):
        return True
    if name_lower.startswith(("id_rsa", "id_ed25519")) and not name_lower.endswith(
        ".pub"
    ):
        return True
    return name_lower.endswith(SECRET_SUFFIXES)


def has_blocked_suffix(path: Path) -> bool:
    name_lower = path.name.lower()
    if name_lower.endswith(BLOCKED_SUFFIX_COMPOUNDS):
        return True
    return path.suffix.lower() in BINARY_OR_ARTIFACT_EXTENSIONS


def is_text_file(file_path: Path) -> bool:
    if is_secret_file(file_path) or has_blocked_suffix(file_path):
        return False

    is_explicit_text = (
        file_path.name in TEXT_FILENAMES or file_path.suffix.lower() in TEXT_EXTENSIONS
    )
    size_limit = MAX_SOURCE_BYTES if is_explicit_text else MAX_FILE_BYTES

    try:
        stats = file_path.stat()
        if stats.st_size > size_limit:
            return False
        if stats.st_size == 0:
            return True
    except OSError:
        return False

    if is_explicit_text:
        return True

    mime, _ = mimetypes.guess_type(str(file_path))
    if mime and (
        mime.startswith("text/")
        or mime
        in {
            "application/json",
            "application/javascript",
            "application/x-sh",
        }
    ):
        return True

    try:
        with open(file_path, "rb") as f:
            chunk = f.read(1024)
            return b"\x00" not in chunk
    except OSError:
        return False


def safe_rel_posix(target: Path, root: Path) -> str | None:
    try:
        return target.relative_to(root).as_posix()
    except ValueError:
        return None


def main() -> None:
    out_file_str = (
        sys.argv[1]
        if len(sys.argv) > 1
        else os.path.expanduser("~/Downloads/full-codebase.txt")
    )
    out_path = Path(out_file_str).resolve()
    root_cwd = Path(".").resolve()

    dir_rules, glob_rules, negated_glob_rules = load_gitignore_rules(root_cwd)
    dumped_count = 0
    total_bytes = 0
    stopped_by: str | None = None

    with open(out_path, "w", encoding="utf-8") as out:
        for root, dirs, files in os.walk(".", topdown=True, followlinks=False):
            if stopped_by is not None:
                dirs[:] = []
                break

            root_path = Path(root).resolve()

            kept_dirs = []
            for d in sorted(dirs):
                candidate = (root_path / d).resolve()
                rel_dir = safe_rel_posix(candidate, root_cwd)
                if rel_dir is None:
                    continue
                if candidate == out_path.parent:
                    continue
                if should_ignore_dir(
                    rel_dir, dir_rules, glob_rules, negated_glob_rules
                ):
                    continue
                kept_dirs.append(d)
            dirs[:] = kept_dirs

            for file in sorted(files):
                if file in SKIP_FILENAMES:
                    continue

                current_file_path = (root_path / file).resolve()
                if current_file_path == out_path:
                    continue

                rel_posix = safe_rel_posix(current_file_path, root_cwd)
                if rel_posix is None:
                    continue
                if matches_glob(rel_posix, file, glob_rules, negated_glob_rules):
                    continue

                if not is_text_file(current_file_path):
                    continue

                display_path = f"./{rel_posix}"
                header = f"\n\n--- FILE: {display_path} ---\n"
                header_bytes = len(header.encode("utf-8"))
                try:
                    file_size = current_file_path.stat().st_size
                except OSError as exc:
                    out.write(header)
                    out.write(f"[error reading file: {exc}]\n")
                    continue

                # Estimation conservative (UTF-8 ASCII = 1 octet/caractere) pour eviter un double buffer
                if total_bytes + header_bytes + file_size > MAX_TOTAL_BYTES:
                    out.write(
                        f"\n\n[stopped: MAX_TOTAL_BYTES ({MAX_TOTAL_BYTES}) reached at {display_path}]\n"
                    )
                    stopped_by = display_path
                    break

                try:
                    content = current_file_path.read_text(
                        encoding="utf-8", errors="replace"
                    )
                except OSError as exc:
                    out.write(header)
                    out.write(f"[error reading file: {exc}]\n")
                    continue

                out.write(header)
                out.write(content)
                total_bytes += header_bytes + file_size
                dumped_count += 1

    status = f" (capped at {stopped_by})" if stopped_by else ""
    print(f"Dumped {dumped_count} files ({total_bytes} bytes){status} to {out_path}")


if __name__ == "__main__":
    main()
