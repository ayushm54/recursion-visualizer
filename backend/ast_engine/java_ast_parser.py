"""Java AST parser.

Uses regex-based extraction for method signatures and recursive calls.
The regex is designed to match method declarations (with return types
like int, void, String, etc.) while excluding class/interface declarations.
"""

from __future__ import annotations

import re
from typing import Any

from .base_parser import BaseASTParser, FunctionInfo, ParseResult

# Match method declarations but NOT class/interface/enum declarations.
# Group 1 = return type, group 2 = method name, group 3 = parameters.
_METHOD_DECL = re.compile(
    r"(?:(?:public|private|protected|static|final|synchronized|abstract)\s+)*"
    r"(?!class\b|interface\b|enum\b|record\b)"
    r"([\w<>\[\]]+)\s+(\w+)\s*\(([^)]*)\)\s*(?:throws\s+[\w,\s]+)?\s*\{",
    re.MULTILINE,
)
_METHOD_CALL = re.compile(r"\b(\w+)\s*\(", re.MULTILINE)


class JavaASTParser(BaseASTParser):
    language = "java"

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

        for match in _METHOD_DECL.finditer(source):
            name = match.group(2)
            raw_params = match.group(3)
            params = []
            if raw_params.strip():
                for p in raw_params.split(","):
                    parts = p.strip().split()
                    if len(parts) >= 2:
                        params.append(parts[-1])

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
        for m in _METHOD_CALL.finditer(body):
            kw = m.group(1)
            if kw in ("if", "for", "while", "switch", "return", "catch"):
                continue
            line_in_body = body[: m.start()].count("\n")
            calls.append({"callee": kw, "line": offset + line_in_body})
        return calls
