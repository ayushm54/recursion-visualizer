"""C/C++ AST parser.

Uses regex-based extraction for function signatures. When Clang tooling
is available in the C++ sandbox, we delegate to libclang for precise
AST analysis. The regex fallback handles typical competitive-programming
style functions.
"""

from __future__ import annotations

import re
from typing import Any

from .base_parser import BaseASTParser, FunctionInfo, ParseResult

_FUNC_DECL = re.compile(
    r"^(\w[\w\s\*&:<>]*?)\s+(\w+)\s*\(([^)]*)\)\s*\{",
    re.MULTILINE,
)
_FUNC_CALL = re.compile(r"\b(\w+)\s*\(", re.MULTILINE)

_CPP_KEYWORDS = frozenset({
    "if", "for", "while", "switch", "return", "catch",
    "sizeof", "alignof", "decltype", "typeid", "static_cast",
    "dynamic_cast", "const_cast", "reinterpret_cast",
    "printf", "scanf", "cout", "cin", "endl",
})


class CppASTParser(BaseASTParser):
    language = "cpp"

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
        functions: list[FunctionInfo] = []
        lines = source.split("\n")

        for match in _FUNC_DECL.finditer(source):
            name = match.group(2)
            raw_params = match.group(3)
            params = []
            if raw_params.strip():
                for p in raw_params.split(","):
                    parts = p.strip().split()
                    if len(parts) >= 2:
                        params.append(parts[-1].lstrip("*&"))

            start_line = source[: match.start()].count("\n") + 1
            end_line = self._find_closing_brace(lines, start_line - 1)
            body = "\n".join(lines[start_line - 1 : end_line])
            calls = self._extract_calls(body, start_line)

            functions.append(
                FunctionInfo(
                    name=name,
                    params=params,
                    start_line=start_line,
                    end_line=end_line,
                    recursive_calls=calls,
                )
            )

        return self._detect_recursion(functions)

    @staticmethod
    def _find_closing_brace(lines: list[str], start_idx: int) -> int:
        depth = 0
        for i in range(start_idx, len(lines)):
            depth += lines[i].count("{") - lines[i].count("}")
            if depth <= 0:
                return i + 1
        return len(lines)

    @staticmethod
    def _extract_calls(body: str, offset: int) -> list[dict[str, Any]]:
        calls: list[dict[str, Any]] = []
        for m in _FUNC_CALL.finditer(body):
            kw = m.group(1)
            if kw in _CPP_KEYWORDS:
                continue
            line_in_body = body[: m.start()].count("\n")
            calls.append({"callee": kw, "line": offset + line_in_body})
        return calls
