from __future__ import annotations

from pathlib import Path

from crap.engines.python_engine import PythonEngine


def test_python_extractor_fixture_extracts_symbols() -> None:
    p = Path(__file__).parent / "fixtures" / "python_sample.py"
    text = p.read_text(encoding="utf-8")
    info = PythonEngine().analyze("tests/fixtures/python_sample.py", text)

    fn_names = {f.name for f in info.functions}
    class_names = {c.name for c in info.classes}
    assert "safe" in fn_names
    assert "risky" in fn_names
    assert "A" in class_names
    assert all(f.start_line > 0 for f in info.functions)


def test_python_risk_rules_detect_expected_findings() -> None:
    p = Path(__file__).parent / "fixtures" / "python_sample.py"
    text = p.read_text(encoding="utf-8")
    info = PythonEngine().analyze("tests/fixtures/python_sample.py", text)

    ids = {f.id for f in info.findings}
    assert "PY-EVAL-EXEC" in ids
    assert "PY-SUBPROCESS-SHELL" in ids
    assert "PY-BARE-EXCEPT" in ids
    assert all(f.evidence and f.evidence[0].start_line > 0 for f in info.findings)
