from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hashlib
import os


@dataclass
class ScannedFile:
    path: str
    sha256: str
    size_bytes: int
    last_modified: float


def read_text_readonly(path: Path) -> str:
    with path.open("r", encoding="utf-8", errors="replace") as f:
        return f.read()


def compute_file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def scanned_file_record(path: Path) -> ScannedFile:
    st = path.stat()
    return ScannedFile(
        path=path.as_posix(),
        sha256=compute_file_hash(path),
        size_bytes=st.st_size,
        last_modified=st.st_mtime,
    )


def ensure_output_dir(root: Path, out_dir: str) -> Path:
    out = (root / out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    return out


def safe_output_path(root: Path, out_dir: str, relative_file: str) -> Path:
    out_root = ensure_output_dir(root, out_dir)
    target = (out_root / relative_file).resolve()
    if os.path.commonpath([str(out_root), str(target)]) != str(out_root):
        raise ValueError("Refusing to write outside output directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    return target
