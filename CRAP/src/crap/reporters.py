from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json

from crap import __version__
from crap.models import ProjectIndex, dataclass_to_dict
from crap.reader import ScannedFile, safe_output_path


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def write_report_json(
    root: Path,
    out_dir: str,
    mode: str,
    index: ProjectIndex,
    resolved_config: dict,
    scanned_files_count: int,
    output_name: str = "report.json",
) -> Path:
    payload = {
        "tool": {"name": "crap", "version": __version__},
        "run": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "mode": mode,
            "config": resolved_config,
            "scanned_files_count": scanned_files_count,
        },
        "summary": {
            "files": len(index.files),
            "findings": len(index.findings),
        },
        "files": dataclass_to_dict(index.files),
        "findings": dataclass_to_dict(index.findings),
    }
    out = safe_output_path(root, out_dir, output_name)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def write_report_md(
    root: Path,
    out_dir: str,
    index: ProjectIndex,
    output_name: str = "report.md",
    changed_items: list[str] | None = None,
) -> Path:
    sev_counts = {"low": 0, "medium": 0, "high": 0}
    for f in index.findings:
        sev_counts[f.severity] = sev_counts.get(f.severity, 0) + 1

    lines = [
        "# Project Summary",
        f"- Files analyzed: {len(index.files)}",
        f"- Findings: {len(index.findings)}",
        "",
    ]
    if changed_items is not None:
        lines.extend(["# Changed Items (diff mode only)"])
        if changed_items:
            lines.extend([f"- {x}" for x in changed_items])
        else:
            lines.append("- None")
        lines.append("")

    lines.extend(
        [
            "# Findings Summary (counts by severity)",
            f"- high: {sev_counts.get('high', 0)}",
            f"- medium: {sev_counts.get('medium', 0)}",
            f"- low: {sev_counts.get('low', 0)}",
            "",
            "# Files Overview",
        ]
    )
    for fi in index.files:
        lines.append(f"- `{fi.path}` ({fi.language})")
    lines.append("")
    lines.append("# Per-File: Purpose + Public API (functions/classes)")
    for fi in index.files:
        lines.append(f"## {fi.path}")
        lines.append(f"- Functions: {', '.join(f.name for f in fi.functions) or 'None'}")
        lines.append(f"- Classes: {', '.join(c.name for c in fi.classes) or 'None'}")
    lines.append("")
    lines.append("# Per-Function: Inputs/Outputs, Side Effects, Error Behavior, Complexity")
    lines.append("- Not fully inferred in v0.1; includes extracted signatures and risk hints.")
    for fi in index.files:
        for fn in fi.functions:
            lines.append(f"- `{fi.path}:{fn.start_line}-{fn.end_line}` `{fn.name}`")
    lines.append("")
    lines.append("# Findings Details (with evidence references)")
    for f in index.findings:
        lines.append(f"## [{f.severity}] {f.id} - {f.title}")
        lines.append(f"{f.description}")
        for ev in f.evidence:
            lines.append(f"- Evidence: `{ev.file_path}:{ev.start_line}-{ev.end_line}` ({ev.kind})")
    if not index.findings:
        lines.append("- No findings.")

    out = safe_output_path(root, out_dir, output_name)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def write_manifest(
    root: Path,
    out_dir: str,
    scanned: list[ScannedFile],
    config_hash: str,
    generated_outputs: list[Path],
) -> Path:
    out = safe_output_path(root, out_dir, "manifest.json")
    output_files = []
    for file in generated_outputs:
        output_files.append({"path": file.as_posix(), "sha256": _sha(file)})
    payload = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tool_version": __version__,
        "config_hash": config_hash,
        "scanned_files": [s.__dict__ for s in scanned],
        "output_files": output_files,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out
