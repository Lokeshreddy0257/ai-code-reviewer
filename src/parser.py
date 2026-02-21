"""Handles reading source files, directories, and GitHub PR diffs."""

import subprocess
from pathlib import Path
from typing import Iterator

from .reviewer import LANGUAGE_MAP

# Extensions to review (skip binaries, configs, etc.)
REVIEWABLE_EXTENSIONS = set(LANGUAGE_MAP.keys())

# Directories to always skip
SKIP_DIRS = {
    ".git", ".venv", "venv", "node_modules", "__pycache__",
    "dist", "build", ".mypy_cache", ".pytest_cache", "migrations",
}


def detect_language(path: str | Path) -> str:
    ext = Path(path).suffix.lower()
    return LANGUAGE_MAP.get(ext, "Unknown")


def read_file(path: str | Path) -> tuple[str, str]:
    """Read a source file. Returns (content, language)."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    content = p.read_text(encoding="utf-8", errors="replace")
    language = detect_language(p)
    return content, language


def iter_directory(directory: str | Path) -> Iterator[Path]:
    """Yield all reviewable source files in a directory tree."""
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    for path in sorted(root.rglob("*")):
        if any(skip in path.parts for skip in SKIP_DIRS):
            continue
        if path.is_file() and path.suffix.lower() in REVIEWABLE_EXTENSIONS:
            yield path


def parse_pr_diff(pr_number: int, repo: str | None = None) -> Iterator[tuple[str, str, str]]:
    """
    Fetch a GitHub PR diff via `gh pr diff` and yield (filename, content, language).
    Only yields files with reviewable extensions.
    """
    cmd = ["gh", "pr", "diff", str(pr_number), "--patch"]
    if repo:
        cmd += ["--repo", repo]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"gh pr diff failed:\n{result.stderr.strip()}")

    yield from _parse_unified_diff(result.stdout)


def _parse_unified_diff(diff_text: str) -> Iterator[tuple[str, str, str]]:
    """Parse a unified diff and yield (filename, added_lines_content, language)."""
    current_file: str | None = None
    current_lines: list[str] = []

    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            # Save previous file
            if current_file and current_lines:
                lang = detect_language(current_file)
                if lang != "Unknown":
                    yield current_file, "\n".join(current_lines), lang

            current_file = line[6:].strip()
            current_lines = []

        elif current_file:
            if line.startswith("+") and not line.startswith("+++"):
                current_lines.append(line[1:])  # Strip leading '+'
            elif line.startswith(" "):
                current_lines.append(line[1:])  # Context line

    # Flush last file
    if current_file and current_lines:
        lang = detect_language(current_file)
        if lang != "Unknown":
            yield current_file, "\n".join(current_lines), lang
