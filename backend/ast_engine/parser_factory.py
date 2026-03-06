from __future__ import annotations

from .base_parser import BaseASTParser
from .cpp_ast_parser import CppASTParser
from .java_ast_parser import JavaASTParser
from .js_ast_parser import JavaScriptASTParser
from .python_ast_parser import PythonASTParser

_PARSERS: dict[str, type[BaseASTParser]] = {
    "python": PythonASTParser,
    "javascript": JavaScriptASTParser,
    "java": JavaASTParser,
    "cpp": CppASTParser,
    "c": CppASTParser,
}


def get_parser(language: str) -> BaseASTParser:
    language = language.lower().strip()
    cls = _PARSERS.get(language)
    if cls is None:
        raise ValueError(
            f"Unsupported language: {language}. "
            f"Supported: {', '.join(_PARSERS)}"
        )
    return cls()
