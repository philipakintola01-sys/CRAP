from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import hashlib
import json

from crap.config import Config
from crap.discovery import discover_source_files
from crap.engines import get_engine_for_file
from crap.ignore import IgnoreMatcher
from crap.models import ProjectIndex
from crap.reader import read_text_readonly, scanned_file_record
from crap.reporters import write_manifest, write_report_json, write_report_md


def run_scan(
    root: Path,
    cfg: Config,
    mode: str = "scan",
    out_name_prefix: str = "report",
    only_files: set[str] | None = None,
    changed_items: list[str] | None = None,
) -> tuple[ProjectIndex, list[Path]]:
    matcher = IgnoreMatcher(
        root=root,
        respect_gitignore=cfg.respect_gitignore,
        include_globs=cfg.include_globs,
        exclude_globs=cfg.exclude_globs,
    )
    discovered = discover_source_files(root, matcher)
    if only_files is not None:
        discovered = [p for p in discovered if p.relative_to(root).as_posix() in only_files]

    index = ProjectIndex()
    scanned = []
    for file in discovered:
        text = read_text_readonly(file)
        engine = get_engine_for_file(file)
        if engine is None:
            continue
        rel = file.relative_to(root).as_posix()
        file_info = engine.analyze(rel, text)
        index.files.append(file_info)
        index.findings.extend(file_info.findings)
        scanned.append(scanned_file_record(file))

    config_dict = asdict(cfg)
    config_hash = hashlib.sha256(json.dumps(config_dict, sort_keys=True).encode("utf-8")).hexdigest()
    report_json = write_report_json(
        root=root,
        out_dir=cfg.output_dir,
        mode=mode,
        index=index,
        resolved_config=config_dict,
        scanned_files_count=len(scanned),
        output_name=f"{out_name_prefix}.json",
    )
    report_md = write_report_md(
        root=root,
        out_dir=cfg.output_dir,
        index=index,
        output_name=f"{out_name_prefix}.md",
        changed_items=changed_items,
    )
    manifest = write_manifest(
        root=root,
        out_dir=cfg.output_dir,
        scanned=scanned,
        config_hash=config_hash,
        generated_outputs=[report_json, report_md],
    )
    return index, [report_json, report_md, manifest]
