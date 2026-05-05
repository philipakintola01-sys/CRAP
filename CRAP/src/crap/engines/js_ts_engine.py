from __future__ import annotations

import re

from crap.engines.base import LanguageEngine
from crap.models import ClassInfo, Evidence, FileInfo, Finding, FunctionInfo, ImportInfo


FUNCTION_DECL_RE = re.compile(r"^\s*(?:export\s+)?function\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\(")
ARROW_ASSIGN_RE = re.compile(r"^\s*(?:const|let|var)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*\(?.*\)?\s*=>")
CLASS_DECL_RE = re.compile(r"^\s*class\s+([A-Za-z_$][A-Za-z0-9_$]*)\b")
IMPORT_RE = re.compile(r"^\s*import\s+.*from\s+['\"]([^'\"]+)['\"]")
REQUIRE_RE = re.compile(r"require\(\s*['\"]([^'\"]+)['\"]\s*\)")
CHILD_IMPORT_NAMED_RE = re.compile(r"^\s*import\s*\{\s*([^}]+)\}\s*from\s*['\"]child_process['\"]")
CHILD_IMPORT_DEFAULT_RE = re.compile(r"^\s*import\s+([A-Za-z_$][A-Za-z0-9_$]*)\s+from\s+['\"]child_process['\"]")


class JsTsEngine(LanguageEngine):
    def __init__(self, language: str) -> None:
        self.language = language

    def analyze(self, file_path: str, text: str) -> FileInfo:
        lines = text.splitlines()
        info = FileInfo(path=file_path, language=self.language)
        child_process_aliases: set[str] = set()

        for i, line in enumerate(lines, start=1):
            if m := CHILD_IMPORT_NAMED_RE.search(line):
                aliases = [x.strip() for x in m.group(1).split(",") if x.strip()]
                child_process_aliases.update(aliases)
            if m := CHILD_IMPORT_DEFAULT_RE.search(line):
                child_process_aliases.add(m.group(1))
            if m := FUNCTION_DECL_RE.search(line):
                info.functions.append(FunctionInfo(name=m.group(1), start_line=i, end_line=i))
            if m := ARROW_ASSIGN_RE.search(line):
                info.functions.append(FunctionInfo(name=m.group(1), start_line=i, end_line=i))
            if m := CLASS_DECL_RE.search(line):
                info.classes.append(ClassInfo(name=m.group(1), start_line=i, end_line=i))
            if m := IMPORT_RE.search(line):
                info.imports.append(ImportInfo(module=m.group(1), start_line=i, end_line=i))
            if m := REQUIRE_RE.search(line):
                info.imports.append(ImportInfo(module=m.group(1), start_line=i, end_line=i))

            info.findings.extend(self._risk_line(file_path, line, i, child_process_aliases))

        return info

    def _risk_line(self, path: str, line: str, line_no: int, child_aliases: set[str]) -> list[Finding]:
        findings: list[Finding] = []
        prefix = "TS" if self.language == "typescript" else "JS"

        if "eval(" in line or "new Function(" in line:
            findings.append(
                _mk(
                    f"{prefix}-EVAL-FUNCTION",
                    "high",
                    "Dynamic code execution",
                    "Detected eval/new Function usage.",
                    path,
                    line_no,
                    self.language,
                )
            )
        if "catch" in line and "{}" in line.replace(" ", ""):
            findings.append(
                _mk(
                    f"{prefix}-EMPTY-CATCH",
                    "medium",
                    "Empty catch block",
                    "Detected likely empty catch block.",
                    path,
                    line_no,
                    self.language,
                )
            )
        child_call_detected = False
        if "child_process" in line and ("exec(" in line or "spawn(" in line):
            child_call_detected = True
        if not child_call_detected:
            for alias in child_aliases:
                if f"{alias}(" in line:
                    child_call_detected = True
                    break

        if child_call_detected:
            findings.append(
                _mk(
                    f"{prefix}-CHILD-PROCESS",
                    "high",
                    "Potentially risky child_process usage",
                    "Detected child_process exec/spawn usage.",
                    path,
                    line_no,
                    self.language,
                )
            )
        return findings


def _mk(rule_id: str, severity: str, title: str, desc: str, path: str, line_no: int, language: str) -> Finding:
    return Finding(
        id=rule_id,
        severity=severity,
        title=title,
        description=desc,
        evidence=[Evidence(file_path=path, start_line=line_no, end_line=line_no, kind="risk")],
        tags=["risk"],
        language=language,
    )
