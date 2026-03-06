from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any


@dataclass
class FunctionInfo:
    name: str
    params: list[str]
    start_line: int
    end_line: int
    is_recursive: bool = False
    recursive_calls: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ParseResult:
    """Result of parsing source code for recursive functions."""

    functions: list[FunctionInfo]
    entry_function: str | None = None
    source: str = ""
    language: str = ""


class BaseASTParser(abc.ABC):
    """Base class for language-specific AST parsers.

    Each subclass is responsible for:
    1. Parsing source code into an AST representation.
    2. Identifying all user-defined functions.
    3. Detecting which functions are recursive (direct or mutual).
    """

    language: str = ""

    @abc.abstractmethod
    def parse(self, source: str) -> ParseResult:
        ...

    @abc.abstractmethod
    def find_recursive_functions(self, source: str) -> list[FunctionInfo]:
        ...

    def _detect_recursion(self, functions: list[FunctionInfo]) -> list[FunctionInfo]:
        """Mark functions that contain calls to themselves (direct recursion)
        or participate in mutual recursion (A calls B, B calls A)."""
        func_names = {f.name for f in functions}
        call_graph: dict[str, set[str]] = {}
        for func in functions:
            callees = set()
            for call in func.recursive_calls:
                if call["callee"] in func_names:
                    callees.add(call["callee"])
            call_graph[func.name] = callees

        for func in functions:
            if func.name == "main":
                continue
            # Direct recursion: function calls itself
            if func.name in call_graph.get(func.name, set()):
                func.is_recursive = True
            # Mutual recursion: A → B → A
            else:
                for callee in call_graph.get(func.name, set()):
                    if func.name in call_graph.get(callee, set()):
                        func.is_recursive = True
                        break
        return functions
