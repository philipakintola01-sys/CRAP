from __future__ import annotations

import ast

from crap.engines.base import LanguageEngine
from crap.models import ClassInfo, Evidence, FileInfo, Finding, FunctionInfo, ImportInfo


class PythonEngine(LanguageEngine):
    language = "python"

    def analyze(self, file_path: str, text: str) -> FileInfo:
        tree = ast.parse(text)
        info = FileInfo(path=file_path, language=self.language)

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                info.functions.append(
                    FunctionInfo(
                        name=node.name,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        async_fn=False,
                    )
                )
            elif isinstance(node, ast.AsyncFunctionDef):
                info.functions.append(
                    FunctionInfo(
                        name=node.name,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        async_fn=True,
                    )
                )
            elif isinstance(node, ast.ClassDef):
                info.classes.append(
                    ClassInfo(
                        name=node.name,
                        start_line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                    )
                )
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    info.imports.append(
                        ImportInfo(module=alias.name, start_line=node.lineno, end_line=node.lineno)
                    )
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                info.imports.append(ImportInfo(module=mod, start_line=node.lineno, end_line=node.lineno))

        info.findings.extend(self._risk_findings(file_path, tree))
        return info

    def _risk_findings(self, file_path: str, tree: ast.AST) -> list[Finding]:
        findings: list[Finding] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn_name = _call_name(node)
                if fn_name in {"eval", "exec"}:
                    findings.append(
                        _mk(
                            "PY-EVAL-EXEC",
                            "high",
                            "Use of eval/exec",
                            f"Detected call to {fn_name}.",
                            file_path,
                            node.lineno,
                            getattr(node, "end_lineno", node.lineno),
                        )
                    )
                if fn_name == "subprocess.Popen" or fn_name == "subprocess.run":
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            findings.append(
                                _mk(
                                    "PY-SUBPROCESS-SHELL",
                                    "high",
                                    "subprocess with shell=True",
                                    "Detected subprocess call with shell=True.",
                                    file_path,
                                    node.lineno,
                                    getattr(node, "end_lineno", node.lineno),
                                )
                            )
            elif isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    findings.append(
                        _mk(
                            "PY-BARE-EXCEPT",
                            "medium",
                            "Bare except block",
                            "Detected `except:` without explicit exception type.",
                            file_path,
                            node.lineno,
                            getattr(node, "end_lineno", node.lineno),
                        )
                    )
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    findings.append(
                        _mk(
                            "PY-EMPTY-EXCEPT",
                            "medium",
                            "Empty except block",
                            "Detected except block that only contains pass.",
                            file_path,
                            node.lineno,
                            getattr(node, "end_lineno", node.lineno),
                        )
                    )
        return findings


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        parts = []
        curr = node.func
        while isinstance(curr, ast.Attribute):
            parts.append(curr.attr)
            curr = curr.value
        if isinstance(curr, ast.Name):
            parts.append(curr.id)
        return ".".join(reversed(parts))
    return ""


def _mk(rule_id: str, severity: str, title: str, desc: str, path: str, s: int, e: int) -> Finding:
    return Finding(
        id=rule_id,
        severity=severity,
        title=title,
        description=desc,
        evidence=[Evidence(file_path=path, start_line=s, end_line=e, kind="risk")],
        tags=["risk"],
        language="python",
    )
