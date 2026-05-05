from __future__ import annotations

from pathlib import Path

from crap.engines.base import LanguageEngine
from crap.engines.js_ts_engine import JsTsEngine
from crap.engines.python_engine import PythonEngine


def get_engine_for_file(path: Path) -> LanguageEngine | None:
    suffix = path.suffix.lower()
    if suffix == ".py":
        return PythonEngine()
    if suffix in {".ts", ".tsx"}:
        return JsTsEngine("typescript")
    if suffix in {".js", ".jsx", ".mjs", ".cjs"}:
        return JsTsEngine("javascript")
    return None
