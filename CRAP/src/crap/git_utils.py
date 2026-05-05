from __future__ import annotations

from pathlib import Path
import subprocess


def git_changed_files(root: Path, base: str) -> list[str]:
    proc = subprocess.run(
        ["git", "--no-pager", "diff", "--name-only", f"{base}...HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]
