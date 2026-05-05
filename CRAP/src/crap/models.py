from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


@dataclass
class Evidence:
    file_path: str
    start_line: int
    end_line: int
    kind: str
    snippet: str | None = None


@dataclass
class FunctionInfo:
    name: str
    start_line: int
    end_line: int
    async_fn: bool = False


@dataclass
class ClassInfo:
    name: str
    start_line: int
    end_line: int


@dataclass
class ImportInfo:
    module: str
    start_line: int
    end_line: int


@dataclass
class Finding:
    id: str
    severity: str
    title: str
    description: str
    evidence: list[Evidence]
    tags: list[str]
    language: str


@dataclass
class FileInfo:
    path: str
    language: str
    functions: list[FunctionInfo] = field(default_factory=list)
    classes: list[ClassInfo] = field(default_factory=list)
    imports: list[ImportInfo] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


@dataclass
class ProjectIndex:
    files: list[FileInfo] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)


def dataclass_to_dict(data: Any) -> Any:
    if isinstance(data, list):
        return [dataclass_to_dict(x) for x in data]
    if hasattr(data, "__dataclass_fields__"):
        return {k: dataclass_to_dict(v) for k, v in asdict(data).items()}
    return data
