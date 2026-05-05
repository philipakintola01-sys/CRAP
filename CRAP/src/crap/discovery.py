from __future__ import annotations

from pathlib import Path

from crap.ignore import IgnoreMatcher


LANGUAGE_EXTENSIONS = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
}


def discover_source_files(root: Path, matcher: IgnoreMatcher) -> list[Path]:
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in LANGUAGE_EXTENSIONS:
            continue
        if matcher.is_ignored(path):
            continue
        files.append(path)
    return sorted(files)
