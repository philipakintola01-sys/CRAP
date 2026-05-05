from __future__ import annotations

from pathlib import Path
import json

from crap.cli import main


def test_cli_scan_creates_reports_and_manifest(tmp_path: Path) -> None:
    src = tmp_path / "example.py"
    src.write_text("def f():\n    return 1\n", encoding="utf-8")
    (tmp_path / ".crap").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".crap" / "config.toml").write_text(
        'output_dir = ".crap"\nrespect_gitignore = true\nsnippets = "short"\nmax_context_lines = 5\n',
        encoding="utf-8",
    )
    old_cwd = Path.cwd()
    try:
        import os
        os.chdir(tmp_path)
        try:
            main(["scan", "."])
        except SystemExit as exc:
            assert exc.code == 0
    finally:
        import os
        os.chdir(old_cwd)

    out = tmp_path / ".crap"
    assert (out / "report.md").exists()
    assert (out / "report.json").exists()
    assert (out / "manifest.json").exists()
    payload = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert "scanned_files" in payload
    assert "output_files" in payload


def test_safe_output_path_blocks_escape(tmp_path: Path) -> None:
    from crap.reader import safe_output_path
    try:
        safe_output_path(tmp_path, ".crap", "../outside.txt")
        assert False, "expected ValueError"
    except ValueError:
        assert True
