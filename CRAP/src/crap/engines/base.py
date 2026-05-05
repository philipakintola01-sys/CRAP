from __future__ import annotations

from abc import ABC, abstractmethod

from crap.models import FileInfo


class LanguageEngine(ABC):
    language: str

    @abstractmethod
    def analyze(self, file_path: str, text: str) -> FileInfo:
        raise NotImplementedError
