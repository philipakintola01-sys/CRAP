from __future__ import annotations

from pathlib import Path
import fnmatch


def _load_ignore_file(path: Path) -> list[str]:
    if not path.exists():
        return []
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        lines.append(stripped)
    return lines


class IgnoreMatcher:
    def __init__(
        self,
        root: Path,
        respect_gitignore: bool,
        include_globs: list[str] | None = None,
        exclude_globs: list[str] | None = None,
    ) -> None:
        self.root = root
        self.include_globs = include_globs or []
        self.exclude_globs = exclude_globs or []
        self.patterns = _load_ignore_file(root / ".crapignore")
        if respect_gitignore:
            self.patterns.extend(_load_ignore_file(root / ".gitignore"))

    def is_ignored(self, path: Path) -> bool:
        rel = path.relative_to(self.root).as_posix()
        if any(fnmatch.fnmatch(rel, p) for p in self.exclude_globs):
            return True
        if self.include_globs:
            if not any(fnmatch.fnmatch(rel, p) for p in self.include_globs):
                return True
        return any(fnmatch.fnmatch(rel, p) for p in self.patterns)
