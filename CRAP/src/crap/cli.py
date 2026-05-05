from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path
import json
import shutil
import subprocess
import sys

from crap.config import DEFAULT_CONFIG_TOML, Config, load_config
from crap.git_utils import git_changed_files
from crap.pipeline import run_scan
from crap.reader import ensure_output_dir, safe_output_path


SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3}


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.project_path).resolve()
    crap_dir = root / ".crap"
    crap_dir.mkdir(parents=True, exist_ok=True)
    cfg = crap_dir / "config.toml"
    if cfg.exists() and not args.force:
        print(f"Config already exists at {cfg}. Use --force to overwrite.")
    else:
        cfg.write_text(DEFAULT_CONFIG_TOML, encoding="utf-8")
        print(f"Created {cfg}")
    ignore = root / ".crapignore"
    if not ignore.exists():
        ignore.write_text("# Add patterns to ignore during CRAP scans\n", encoding="utf-8")
        print(f"Created {ignore}")
    return 0


def _resolved_config(root: Path, args: argparse.Namespace) -> Config:
    cfg = load_config(root)
    if args.out:
        cfg.output_dir = args.out
    if args.snippets:
        cfg.snippets = args.snippets
    if args.respect_gitignore is not None:
        cfg.respect_gitignore = args.respect_gitignore
    if args.include:
        cfg.include_globs = args.include
    if args.exclude:
        cfg.exclude_globs = args.exclude
    if args.max_context_lines is not None:
        cfg.max_context_lines = args.max_context_lines
    return cfg


def cmd_scan(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    cfg = _resolved_config(root, args)
    index, outputs = run_scan(root=root, cfg=cfg, mode="scan", out_name_prefix="report")
    print(f"Scanned files: {len(index.files)} | findings: {len(index.findings)}")
    for out in outputs:
        print(out)
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    root = Path(".").resolve()
    cfg = _resolved_config(root, args)
    changed = git_changed_files(root, args.base)
    changed_set = set(changed)
    index, outputs = run_scan(
        root=root,
        cfg=cfg,
        mode="diff",
        out_name_prefix="diff_report",
        only_files=changed_set,
        changed_items=changed,
    )
    print(f"Changed files analyzed: {len(index.files)} | findings: {len(index.findings)}")
    for out in outputs:
        print(out)
    return 0


def _parse_target(target: str) -> tuple[Path, tuple[int, int] | None]:
    if ":" not in target:
        return Path(target), None
    file_part, range_part = target.split(":", 1)
    if "-" in range_part:
        s, e = range_part.split("-", 1)
        return Path(file_part), (int(s), int(e))
    line = int(range_part)
    return Path(file_part), (line, line)


def cmd_explain(args: argparse.Namespace) -> int:
    root = Path(".").resolve()
    target_file, line_range = _parse_target(args.target)
    target_abs = (root / target_file).resolve()
    rel = target_abs.relative_to(root).as_posix()
    cfg = _resolved_config(root, args)
    index, _ = run_scan(root=root, cfg=cfg, mode="explain", out_name_prefix="report")
    match = next((f for f in index.files if f.path == rel), None)
    if match is None:
        print("Target not detected in analyzed files.")
        return 1

    lines = []
    lines.append(f"# Explain: {rel}")
    lines.append(f"Language: {match.language}")
    lines.append(f"Functions: {', '.join(fn.name for fn in match.functions) or 'None'}")
    lines.append(f"Classes: {', '.join(c.name for c in match.classes) or 'None'}")
    if line_range:
        s, e = line_range
        lines.append(f"Requested range: {s}-{e}")
    lines.append("Side effects: Not detected deterministically in explain summary.")
    lines.append("Error behavior: Not detected deterministically in explain summary.")
    lines.append("Risk flags:")
    related = []
    if line_range:
        s, e = line_range
        for f in match.findings:
            if any(ev.start_line <= e and ev.end_line >= s for ev in f.evidence):
                related.append(f)
    else:
        related = match.findings
    if not related:
        lines.append("- Not detected")
    else:
        for f in related:
            for ev in f.evidence:
                lines.append(f"- [{f.severity}] {f.id} at {ev.file_path}:{ev.start_line}-{ev.end_line}")
    text = "\n".join(lines)

    if args.out:
        cfg.output_dir = args.out
        out_name = f"explain_{rel.replace('/', '_').replace(':', '_')}.md"
        out = safe_output_path(root, cfg.output_dir, out_name)
        out.write_text(text + "\n", encoding="utf-8")
        print(out)
    else:
        print(text)
    return 0


def _latest_report_path(root: Path, out_dir: str, format_name: str) -> Path:
    file_name = "report.md" if format_name == "md" else "report.json"
    p = (root / out_dir / file_name).resolve()
    if p.exists():
        return p
    fallback = (root / out_dir / ("diff_report.md" if format_name == "md" else "diff_report.json")).resolve()
    return fallback


def cmd_report(args: argparse.Namespace) -> int:
    root = Path(".").resolve()
    cfg = load_config(root)
    src = _latest_report_path(root, cfg.output_dir, args.format)
    if not src.exists():
        print("No report found.")
        return 1
    content = src.read_text(encoding="utf-8")
    if args.out:
        Path(args.out).write_text(content, encoding="utf-8")
    else:
        print(content)
    return 0


def cmd_findings(args: argparse.Namespace) -> int:
    root = Path(".").resolve()
    cfg = load_config(root)
    report = _latest_report_path(root, cfg.output_dir, "json")
    if not report.exists():
        print("No report.json or diff_report.json found.")
        return 1
    payload = json.loads(report.read_text(encoding="utf-8"))
    findings = payload.get("findings", [])
    if args.severity:
        min_sev = SEVERITY_ORDER[args.severity]
        findings = [f for f in findings if SEVERITY_ORDER.get(f.get("severity", "low"), 1) >= min_sev]

    grouped: dict[str, list[dict]] = defaultdict(list)
    key = args.group_by
    for f in findings:
        if key == "file":
            file_key = f.get("evidence", [{}])[0].get("file_path", "unknown")
            grouped[file_key].append(f)
        elif key == "severity":
            grouped[f.get("severity", "unknown")].append(f)
        else:
            grouped[f.get("id", "unknown")].append(f)

    for group, items in grouped.items():
        print(f"# {group}")
        for i in items:
            ev = i.get("evidence", [{}])[0]
            print(f"- {i.get('id')} [{i.get('severity')}] {i.get('title')} @ {ev.get('file_path')}:{ev.get('start_line')}-{ev.get('end_line')}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(".").resolve()
    cfg = _resolved_config(root, args)
    if args.diff:
        if not args.base:
            print("--base is required when --diff is set")
            return 1
        changed = set(git_changed_files(root, args.base))
        index, _ = run_scan(root=root, cfg=cfg, mode="diff", out_name_prefix="diff_report", only_files=changed)
    else:
        index, _ = run_scan(root=root, cfg=cfg, mode="scan", out_name_prefix="report")

    threshold = SEVERITY_ORDER[args.fail_on]
    failed = [f for f in index.findings if SEVERITY_ORDER.get(f.severity, 1) >= threshold]
    print(f"Findings at or above {args.fail_on}: {len(failed)}")
    if failed:
        return 2
    return 0


def cmd_clean(args: argparse.Namespace) -> int:
    root = Path(".").resolve()
    cfg = load_config(root)
    out = ensure_output_dir(root, cfg.output_dir)
    if args.all:
        shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True, exist_ok=True)
        print(f"Cleaned all generated files in {out}")
        return 0
    to_remove = []
    if args.reports:
        to_remove.extend(list(out.glob("*report*.md")))
        to_remove.extend(list(out.glob("*report*.json")))
        to_remove.extend(list(out.glob("findings.md")))
        to_remove.extend(list(out.glob("manifest.json")))
    if args.cache:
        to_remove.extend(list(out.glob("cache*")))
    for p in to_remove:
        if p.is_file():
            p.unlink(missing_ok=True)
    print(f"Removed {len(to_remove)} items from {out}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    root = Path(args.path).resolve()
    errors = 0

    git_ok = subprocess.run(["git", "--version"], capture_output=True, text=True, check=False)
    if git_ok.returncode == 0:
        print("Git: OK")
    else:
        errors += 1
        print("Git: FAIL - git not found in PATH")

    try:
        list(root.iterdir())
        print("Read permissions: OK")
    except Exception as exc:
        errors += 1
        print(f"Read permissions: FAIL - {exc}")

    print("Parsers: OK (Python AST + deterministic JS/TS pattern analysis)")

    if args.llm:
        env = args.api_key_env
        import os
        if not env or env not in os.environ:
            errors += 1
            print("LLM key: FAIL - missing API key env var")
        else:
            print("LLM key: OK")
    else:
        print("LLM key: SKIP (--llm not enabled)")

    return 0 if errors == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="crap", description="Code Reader for Assisted Programming")
    sub = p.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Initialize CRAP config")
    init.add_argument("project_path", nargs="?", default=".")
    init.add_argument("--force", action="store_true")
    init.set_defaults(func=cmd_init)

    scan = sub.add_parser("scan", help="Scan codebase and generate reports")
    scan.add_argument("path", nargs="?", default=".")
    scan.add_argument("--out", default=None)
    scan.add_argument("--format", choices=["md", "json", "both"], default="both")
    scan.add_argument("--snippets", choices=["off", "short", "full"], default=None)
    scan.add_argument("--include", action="append", default=[])
    scan.add_argument("--exclude", action="append", default=[])
    scan.add_argument("--respect-gitignore", dest="respect_gitignore", action=argparse.BooleanOptionalAction, default=None)
    scan.add_argument("--no-llm", dest="llm", action="store_false", default=False)
    scan.add_argument("--llm", dest="llm", action="store_true", default=False)
    scan.add_argument("--provider", default=None)
    scan.add_argument("--api-key-env", default=None)
    scan.add_argument("--max-context-lines", type=int, default=None)
    scan.add_argument("--redact-secrets", dest="redact_secrets", action=argparse.BooleanOptionalAction, default=True)
    scan.set_defaults(func=cmd_scan)

    diff = sub.add_parser("diff", help="Analyze only changed files against a base ref")
    diff.add_argument("--base", required=True)
    diff.add_argument("--out", default=None)
    diff.add_argument("--snippets", choices=["off", "short", "full"], default=None)
    diff.add_argument("--llm", action="store_true", default=False)
    diff.add_argument("--no-llm", dest="llm", action="store_false")
    diff.add_argument("--fail-on", choices=["low", "medium", "high"], default="high")
    diff.add_argument("--include", action="append", default=[])
    diff.add_argument("--exclude", action="append", default=[])
    diff.add_argument("--respect-gitignore", dest="respect_gitignore", action=argparse.BooleanOptionalAction, default=None)
    diff.add_argument("--max-context-lines", type=int, default=None)
    diff.set_defaults(func=cmd_diff)

    explain = sub.add_parser("explain", help="Explain a file or line range target")
    explain.add_argument("target")
    explain.add_argument("--out", default=None)
    explain.add_argument("--snippets", choices=["off", "short", "full"], default=None)
    explain.add_argument("--llm", action="store_true", default=False)
    explain.add_argument("--no-llm", dest="llm", action="store_false")
    explain.add_argument("--include", action="append", default=[])
    explain.add_argument("--exclude", action="append", default=[])
    explain.add_argument("--respect-gitignore", dest="respect_gitignore", action=argparse.BooleanOptionalAction, default=None)
    explain.add_argument("--max-context-lines", type=int, default=None)
    explain.set_defaults(func=cmd_explain)

    report = sub.add_parser("report", help="Render latest generated report")
    report.add_argument("--format", choices=["md", "json"], default="md")
    report.add_argument("--out", default=None)
    report.set_defaults(func=cmd_report)

    findings = sub.add_parser("findings", help="List filtered/grouped findings from latest report")
    findings.add_argument("--severity", choices=["low", "medium", "high"], default=None)
    findings.add_argument("--group-by", choices=["file", "severity", "rule"], default="severity")
    findings.set_defaults(func=cmd_findings)

    check = sub.add_parser("check", help="CI pass/fail based on severity threshold")
    check.add_argument("--fail-on", choices=["low", "medium", "high"], default="high")
    check.add_argument("--diff", action="store_true", default=False)
    check.add_argument("--base", default=None)
    check.add_argument("--out", default=None)
    check.add_argument("--include", action="append", default=[])
    check.add_argument("--exclude", action="append", default=[])
    check.add_argument("--respect-gitignore", dest="respect_gitignore", action=argparse.BooleanOptionalAction, default=None)
    check.add_argument("--max-context-lines", type=int, default=None)
    check.add_argument("--snippets", choices=["off", "short", "full"], default=None)
    check.set_defaults(func=cmd_check)

    clean = sub.add_parser("clean", help="Clean generated outputs and caches")
    clean.add_argument("--reports", action="store_true", default=False)
    clean.add_argument("--cache", action="store_true", default=False)
    clean.add_argument("--all", action="store_true", default=False)
    clean.set_defaults(func=cmd_clean)

    doctor = sub.add_parser("doctor", help="Diagnose environment/config issues")
    doctor.add_argument("path", nargs="?", default=".")
    doctor.add_argument("--llm", action="store_true", default=False)
    doctor.add_argument("--api-key-env", default=None)
    doctor.set_defaults(func=cmd_doctor)

    return p


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    code = args.func(args)
    raise SystemExit(code)


if __name__ == "__main__":
    main(sys.argv[1:])
