from __future__ import annotations

from pathlib import Path

from crap.engines.js_ts_engine import JsTsEngine


def test_typescript_extractor_fixture_extracts_symbols() -> None:
    p = Path(__file__).parent / "fixtures" / "sample.ts"
    text = p.read_text(encoding="utf-8")
    info = JsTsEngine("typescript").analyze("tests/fixtures/sample.ts", text)

    fn_names = {f.name for f in info.functions}
    assert "good" in fn_names
    assert "bad" in fn_names
    assert any(i.module == "child_process" for i in info.imports)


def test_typescript_risk_rules_detect_expected_findings() -> None:
    p = Path(__file__).parent / "fixtures" / "sample.ts"
    text = p.read_text(encoding="utf-8")
    info = JsTsEngine("typescript").analyze("tests/fixtures/sample.ts", text)
    ids = {f.id for f in info.findings}

    assert "TS-EVAL-FUNCTION" in ids
    assert "TS-CHILD-PROCESS" in ids
    assert all(f.evidence and f.evidence[0].start_line > 0 for f in info.findings)
