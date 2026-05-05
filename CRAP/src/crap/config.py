from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import tomllib


DEFAULT_OUTPUT_DIR = ".crap"


@dataclass
class Config:
    output_dir: str = DEFAULT_OUTPUT_DIR
    snippets: str = "short"
    respect_gitignore: bool = True
    max_context_lines: int = 5
    include_globs: list[str] = field(default_factory=list)
    exclude_globs: list[str] = field(default_factory=list)


def load_config(project_path: Path) -> Config:
    cfg_file = project_path / ".crap" / "config.toml"
    if not cfg_file.exists():
        return Config()
    with cfg_file.open("rb") as f:
        raw = tomllib.load(f)
    return Config(
        output_dir=raw.get("output_dir", DEFAULT_OUTPUT_DIR),
        snippets=raw.get("snippets", "short"),
        respect_gitignore=raw.get("respect_gitignore", True),
        max_context_lines=int(raw.get("max_context_lines", 5)),
        include_globs=list(raw.get("include_globs", [])),
        exclude_globs=list(raw.get("exclude_globs", [])),
    )


DEFAULT_CONFIG_TOML = """output_dir = ".crap"
snippets = "short"
respect_gitignore = true
max_context_lines = 5
include_globs = []
exclude_globs = []
"""
