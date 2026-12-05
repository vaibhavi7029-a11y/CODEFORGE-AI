"""Typed data structures for the CODEFORGE pipeline."""
from dataclasses import asdict, dataclass, field
from typing import Any

@dataclass(frozen=True)
class CodeSymbol:
    name: str
    kind: str
    file_path: str
    line: int
    docstring: str = ""
    parameters: tuple[str, ...] = ()

@dataclass(frozen=True)
class TodoItem:
    marker: str
    text: str
    file_path: str
    line: int

@dataclass
class RepositoryAnalysis:
    root: str
    files_scanned: int = 0
    python_files: list[str] = field(default_factory=list)
    symbols: list[CodeSymbol] = field(default_factory=list)
    todos: list[TodoItem] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "files_scanned": self.files_scanned,
            "python_files": self.python_files,
            "symbols": [asdict(x) for x in self.symbols],
            "todos": [asdict(x) for x in self.todos],
            "errors": self.errors,
        }

@dataclass
class CodingChallenge:
    challenge_id: str
    title: str
    difficulty: str
    summary: str
    context: str
    requirements: list[str]
    acceptance_criteria: list[str]
    source_file: str
    source_symbol: str
    source_line: int
    seed: int
    status: str = "draft_requires_review"
    test_strategy: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)