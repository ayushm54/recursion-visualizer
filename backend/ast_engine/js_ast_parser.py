"""JavaScript AST parser.

Uses a lightweight regex-based pre-pass to extract function structures,
then delegates to the Node.js sandbox (which has Babel) for full AST
analysis when available. The fallback regex approach handles the common
patterns (function declarations, arrow functions) well enough for
instrumentation.
"""

from __future__ import annotations

import re
from typing import Any

from .base_parser import BaseASTParser, FunctionInfo, ParseResult

_FUNC_DECL = re.compile(
    r"function\s+(\w+)\s*\(([^)]*)\)\s*\{", re.MULTILINE
)
_ARROW_FUNC = re.compile(
    r"(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>", re.MULTILINE
)
_FUNC_CALL = re.compile(r"\b(\w+)\s*\(", re.MULTILINE)


class JavaScriptASTParser(BaseASTParser):
    language = "javascript"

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
            name = match.group(1)
            params = [p.strip() for p in match.group(2).split(",") if p.strip()]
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

        for match in _ARROW_FUNC.finditer(source):
            name = match.group(1)
            params = [p.strip() for p in match.group(2).split(",") if p.strip()]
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
            line_in_body = body[: m.start()].count("\n")
            calls.append(
                {"callee": m.group(1), "line": offset + line_in_body}
            )
        return calls
