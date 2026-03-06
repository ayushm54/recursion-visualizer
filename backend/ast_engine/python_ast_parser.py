"""Python AST parser using the built-in `ast` module.

Walks the AST to discover function definitions, detect recursive calls,
and extract parameter names and line-number ranges.
"""

from __future__ import annotations

import ast
from typing import Any

from .base_parser import BaseASTParser, FunctionInfo, ParseResult


class _RecursiveCallVisitor(ast.NodeVisitor):
    """Collects all Name-based function calls inside a function body."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def visit_Call(self, node: ast.Call) -> None:  # noqa: N802
        if isinstance(node.func, ast.Name):
            self.calls.append(
                {
                    "callee": node.func.id,
                    "line": node.lineno,
                    "args": [ast.dump(a) for a in node.args],
                }
            )
        self.generic_visit(node)


class PythonASTParser(BaseASTParser):
    language = "python"

    def parse(self, source: str) -> ParseResult:
        functions = self.find_recursive_functions(source)
        entry = functions[0].name if functions else None
        return ParseResult(
            functions=functions,
            entry_function=entry,
            source=source,
            language=self.language,
        )

    def find_recursive_functions(self, source: str) -> list[FunctionInfo]:
        tree = ast.parse(source)
        functions: list[FunctionInfo] = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef):
                continue

            params = [arg.arg for arg in node.args.args]
            visitor = _RecursiveCallVisitor()
            visitor.visit(node)

            fi = FunctionInfo(
                name=node.name,
                params=params,
                start_line=node.lineno,
                end_line=node.end_lineno or node.lineno,
                recursive_calls=visitor.calls,
            )
            functions.append(fi)

        return self._detect_recursion(functions)
