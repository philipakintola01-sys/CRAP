from __future__ import annotations

from pathlib import Path

from crap.engines.js_ts_engine import JsTsEngine


def test_javascript_extractor_fixture_extracts_symbols() -> None:
    p = Path(__file__).parent / "fixtures" / "sample.js"
    text = p.read_text(encoding="utf-8")
    info = JsTsEngine("javascript").analyze("tests/fixtures/sample.js", text)

    fn_names = {f.name for f in info.functions}
    assert "ok" in fn_names
    assert "bad" in fn_names
    assert any(i.module == "child_process" for i in info.imports)


def test_javascript_risk_rules_detect_expected_findings() -> None:
    p = Path(__file__).parent / "fixtures" / "sample.js"
    text = p.read_text(encoding="utf-8")
    info = JsTsEngine("javascript").analyze("tests/fixtures/sample.js", text)
    ids = {f.id for f in info.findings}

    assert "JS-EVAL-FUNCTION" in ids
    assert "JS-CHILD-PROCESS" in ids
    assert all(f.evidence and f.evidence[0].start_line > 0 for f in info.findings)
