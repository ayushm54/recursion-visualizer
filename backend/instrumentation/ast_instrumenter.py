"""AST-based instrumentation engine.

Transforms user code by inserting trace hooks at key program points
WITHOUT using regex replacement. Each language has a dedicated
instrumentation strategy that operates on the parsed structure.

Trace hooks capture: function entry, argument values, variable
assignments, return values, call depth, and parent relationships.
"""

from __future__ import annotations

import ast
import copy
import re
import textwrap
from typing import Any

from ast_engine.base_parser import FunctionInfo, ParseResult


class ASTInstrumenter:
    """Instruments source code by inserting tracing calls via AST rewriting."""

    def instrument(self, parse_result: ParseResult) -> str:
        language = parse_result.language
        if language == "python":
            return self._instrument_python(parse_result)
        elif language == "javascript":
            return self._instrument_javascript(parse_result)
        elif language == "java":
            return self._instrument_java(parse_result)
        elif language in ("cpp", "c"):
            return self._instrument_cpp(parse_result)
        raise ValueError(f"Unsupported language: {language}")

    # ── Python instrumentation via AST rewriting ─────────────────────

    def _instrument_python(self, pr: ParseResult) -> str:
        tree = ast.parse(pr.source)
        transformer = _PythonTraceTransformer(
            {f.name for f in pr.functions if f.is_recursive}
        )
        new_tree = transformer.visit(tree)
        ast.fix_missing_locations(new_tree)

        runtime = textwrap.dedent("""\
            import json, sys, time

            __trace_events__ = []
            __call_id_counter__ = [0]
            __call_stack__ = []

            def __trace_call__(func_name, args, line):
                __call_id_counter__[0] += 1
                cid = __call_id_counter__[0]
                parent = __call_stack__[-1] if __call_stack__ else None
                depth = len(__call_stack__)
                event = {
                    "event": "call",
                    "id": cid,
                    "parent": parent,
                    "function": func_name,
                    "args": {k: repr(v) for k, v in args.items()},
                    "depth": depth,
                    "line": line,
                    "timestamp": time.time_ns(),
                }
                __trace_events__.append(event)
                __call_stack__.append(cid)
                return cid

            def __trace_assign__(call_id, var_name, value, line):
                event = {
                    "event": "assign",
                    "call_id": call_id,
                    "variable": var_name,
                    "value": repr(value),
                    "line": line,
                    "timestamp": time.time_ns(),
                }
                __trace_events__.append(event)

            def __trace_return__(call_id, value, line):
                event = {
                    "event": "return",
                    "id": call_id,
                    "value": repr(value),
                    "line": line,
                    "timestamp": time.time_ns(),
                }
                __trace_events__.append(event)
                if __call_stack__ and __call_stack__[-1] == call_id:
                    __call_stack__.pop()

            def __trace_branch__(call_id, branch_type, condition, line):
                event = {
                    "event": "branch",
                    "call_id": call_id,
                    "branch_type": branch_type,
                    "condition": repr(condition),
                    "line": line,
                    "timestamp": time.time_ns(),
                }
                __trace_events__.append(event)
        """)

        footer = textwrap.dedent("""\
            import json
            print("__TRACE_START__")
            print(json.dumps(__trace_events__))
            print("__TRACE_END__")
        """)

        instrumented = ast.unparse(new_tree)
        return runtime + "\n" + instrumented + "\n" + footer

    # ── JavaScript instrumentation ───────────────────────────────────

    def _instrument_javascript(self, pr: ParseResult) -> str:
        recursive_fns = [f for f in pr.functions if f.is_recursive]
        if not recursive_fns:
            recursive_fns = pr.functions[:1]
        return self._gen_js_instrumented(pr.source, recursive_fns)

    def _instrument_java(self, pr: ParseResult) -> str:
        recursive_fns = [f for f in pr.functions if f.is_recursive]
        if not recursive_fns:
            recursive_fns = pr.functions[:1]
        return self._gen_java_instrumented(pr.source, recursive_fns)

    def _instrument_cpp(self, pr: ParseResult) -> str:
        recursive_fns = [f for f in pr.functions if f.is_recursive]
        if not recursive_fns:
            recursive_fns = pr.functions[:1]
        return self._gen_cpp_instrumented(pr.source, recursive_fns)

    # ── JavaScript ───────────────────────────────────────────────────

    def _gen_js_instrumented(self, source: str, fns: list[FunctionInfo]) -> str:
        runtime = textwrap.dedent("""\
            const __trace_events__ = [];
            let __call_id_counter__ = 0;
            const __call_stack__ = [];

            function __trace_call__(funcName, args, line) {
                __call_id_counter__++;
                const cid = __call_id_counter__;
                const parent = __call_stack__.length > 0
                    ? __call_stack__[__call_stack__.length - 1] : null;
                const depth = __call_stack__.length;
                __trace_events__.push({
                    event: "call", id: cid, parent, function: funcName,
                    args: Object.fromEntries(
                        Object.entries(args).map(([k,v]) => [k, JSON.stringify(v)])
                    ),
                    depth, line, timestamp: Date.now()
                });
                __call_stack__.push(cid);
                return cid;
            }

            function __trace_return__(callId, value, line) {
                __trace_events__.push({
                    event: "return", id: callId,
                    value: JSON.stringify(value), line, timestamp: Date.now()
                });
                if (__call_stack__[__call_stack__.length-1] === callId)
                    __call_stack__.pop();
            }
        """)

        instrumented = self._inject_traces_text(source, fns, "javascript")

        footer = textwrap.dedent("""\
            console.log("__TRACE_START__");
            console.log(JSON.stringify(__trace_events__));
            console.log("__TRACE_END__");
        """)

        return runtime + "\n" + instrumented + "\n" + footer

    # ── Java ─────────────────────────────────────────────────────────

    def _gen_java_instrumented(self, source: str, fns: list[FunctionInfo]) -> str:
        """Generate self-contained Java with embedded trace runtime.

        Strategy: inject trace helper methods and fields directly into
        the user's class, add trace hooks into recursive methods, and
        add printTrace() call at the end of main().
        """
        trace_fields = textwrap.dedent("""\
            static java.util.List<java.util.Map<String,Object>> __events__ = new java.util.ArrayList<>();
            static int __callIdCounter__ = 0;
            static java.util.ArrayDeque<Integer> __callStack__ = new java.util.ArrayDeque<>();

            static int __traceCall__(String fn, java.util.Map<String,Object> args, int line) {
                __callIdCounter__++;
                int cid = __callIdCounter__;
                Integer parent = __callStack__.isEmpty() ? null : __callStack__.peek();
                int depth = __callStack__.size();
                java.util.Map<String,Object> e = new java.util.LinkedHashMap<>();
                e.put("event", "call"); e.put("id", cid); e.put("parent", parent);
                e.put("function", fn); e.put("args", args); e.put("depth", depth);
                e.put("line", line); e.put("timestamp", System.nanoTime());
                __events__.add(e);
                __callStack__.push(cid);
                return cid;
            }

            static void __traceReturn__(int callId, Object value, int line) {
                java.util.Map<String,Object> e = new java.util.LinkedHashMap<>();
                e.put("event", "return"); e.put("id", callId);
                e.put("value", String.valueOf(value)); e.put("line", line);
                e.put("timestamp", System.nanoTime());
                __events__.add(e);
                if (!__callStack__.isEmpty() && __callStack__.peek() == callId)
                    __callStack__.pop();
            }

            static void __printTrace__() {
                System.out.println("__TRACE_START__");
                StringBuilder sb = new StringBuilder("[");
                for (int i = 0; i < __events__.size(); i++) {
                    if (i > 0) sb.append(",");
                    java.util.Map<String,Object> ev = __events__.get(i);
                    sb.append("{");
                    boolean first = true;
                    for (java.util.Map.Entry<String,Object> entry : ev.entrySet()) {
                        if (!first) sb.append(",");
                        first = false;
                        sb.append("\\"").append(entry.getKey()).append("\\":");
                        Object v = entry.getValue();
                        if (v == null) sb.append("null");
                        else if (v instanceof Number) sb.append(v);
                        else if (v instanceof java.util.Map) {
                            sb.append("{");
                            boolean mf = true;
                            for (Object me : ((java.util.Map<?,?>)v).entrySet()) {
                                if (!mf) sb.append(",");
                                mf = false;
                                java.util.Map.Entry<?,?> mentry = (java.util.Map.Entry<?,?>)me;
                                sb.append("\\"").append(mentry.getKey()).append("\\":");
                                sb.append("\\"").append(mentry.getValue()).append("\\"");
                            }
                            sb.append("}");
                        } else {
                            sb.append("\\"").append(String.valueOf(v).replace("\\"", "\\\\\\"")).append("\\"");
                        }
                    }
                    sb.append("}");
                }
                sb.append("]");
                System.out.println(sb.toString());
                System.out.println("__TRACE_END__");
            }
        """)

        # Insert __printTrace__() into main BEFORE trace injection so we
        # can anchor on the original closing brace reliably.
        source_with_print = self._insert_before_last_brace_of_main(
            source, "        __printTrace__();\n"
        )

        instrumented = self._inject_traces_text(source_with_print, fns, "java")

        # Insert trace fields after the opening brace of the class
        class_open = re.search(r'(class\s+\w+\s*\{)', instrumented)
        if class_open:
            insert_pos = class_open.end()
            instrumented = (
                instrumented[:insert_pos]
                + "\n"
                + trace_fields
                + instrumented[insert_pos:]
            )

        return instrumented

    @staticmethod
    def _insert_before_last_brace_of_main(source: str, statement: str) -> str:
        """Insert a statement just before the closing brace of main()."""
        main_match = re.search(
            r'public\s+static\s+void\s+main\s*\([^)]*\)\s*\{', source
        )
        if not main_match:
            # Fallback: just before the very last }
            last_brace = source.rfind("}")
            if last_brace != -1:
                second_last = source.rfind("}", 0, last_brace)
                if second_last != -1:
                    return source[:second_last] + statement + source[second_last:]
            return source

        start = main_match.end()
        depth = 1
        pos = start
        while pos < len(source) and depth > 0:
            if source[pos] == "{":
                depth += 1
            elif source[pos] == "}":
                depth -= 1
            pos += 1

        closing_brace = pos - 1
        return source[:closing_brace] + statement + source[closing_brace:]

    # ── C/C++ ────────────────────────────────────────────────────────

    def _gen_cpp_instrumented(self, source: str, fns: list[FunctionInfo]) -> str:
        runtime = textwrap.dedent("""\
            #include <iostream>
            #include <vector>
            #include <string>
            #include <sstream>
            #include <stack>
            #include <chrono>
            using namespace std;

            struct __TraceEvent__ {
                std::string type;
                int id;
                int parent;
                std::string function;
                std::string args;
                int depth;
                int line;
                std::string value;
                long long timestamp;
            };

            std::vector<__TraceEvent__> __trace_events__;
            int __call_id_counter__ = 0;
            std::stack<int> __call_stack__;

            int __trace_call__(const std::string& funcName, const std::string& args, int line) {
                __call_id_counter__++;
                int cid = __call_id_counter__;
                int parent = __call_stack__.empty() ? -1 : __call_stack__.top();
                int depth = (int)__call_stack__.size();
                auto ts = std::chrono::high_resolution_clock::now().time_since_epoch().count();
                __trace_events__.push_back({std::string("call"), cid, parent, funcName, args, depth, line, std::string(""), ts});
                __call_stack__.push(cid);
                return cid;
            }

            void __trace_return__(int callId, const std::string& value, int line) {
                auto ts = std::chrono::high_resolution_clock::now().time_since_epoch().count();
                __trace_events__.push_back({std::string("return"), callId, -1, std::string(""), std::string(""), -1, line, value, ts});
                if (!__call_stack__.empty() && __call_stack__.top() == callId)
                    __call_stack__.pop();
            }

            void __print_trace__() {
                std::cout << "__TRACE_START__" << std::endl;
                std::cout << "[";
                for (size_t i = 0; i < __trace_events__.size(); i++) {
                    auto& e = __trace_events__[i];
                    if (i > 0) std::cout << ",";
                    std::cout << "{\\"event\\":\\"" << e.type
                              << "\\",\\"id\\":" << e.id
                              << ",\\"parent\\":" << e.parent
                              << ",\\"function\\":\\"" << e.function
                              << "\\",\\"args\\":\\"" << e.args
                              << "\\",\\"depth\\":" << e.depth
                              << ",\\"line\\":" << e.line
                              << ",\\"value\\":\\"" << e.value
                              << "\\",\\"timestamp\\":" << e.timestamp << "}";
                }
                std::cout << "]" << std::endl;
                std::cout << "__TRACE_END__" << std::endl;
            }
        """)

        # Insert __print_trace__() into main BEFORE injecting trace hooks,
        # so that the original `return 0;` is still intact to anchor on.
        source_with_print = self._insert_print_trace_in_main_cpp(source)

        # Now inject trace hooks into recursive function bodies.
        instrumented = self._inject_traces_text(source_with_print, fns, "cpp")

        # Strip includes that the runtime already provides.
        instrumented = self._strip_includes(instrumented)

        return runtime + "\n" + instrumented

    @staticmethod
    def _strip_includes(source: str) -> str:
        """Remove #include and using directives that the runtime already provides."""
        lines = source.split("\n")
        result = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("#include"):
                continue
            if stripped.startswith("using namespace"):
                continue
            result.append(line)
        return "\n".join(result)

    @staticmethod
    def _insert_print_trace_in_main_cpp(source: str) -> str:
        """Insert __print_trace__() before `return 0;` in main(), or before
        the closing brace of main() if no return is found."""
        main_match = re.search(r'int\s+main\s*\([^)]*\)\s*\{', source)
        if not main_match:
            return source

        start = main_match.end()
        depth = 1
        pos = start
        while pos < len(source) and depth > 0:
            if source[pos] == "{":
                depth += 1
            elif source[pos] == "}":
                depth -= 1
            pos += 1
        closing_brace = pos - 1

        # Try to insert before `return 0;`
        main_body = source[start:closing_brace]
        return_match = re.search(r'(\s*return\s+0\s*;)', main_body)
        if return_match:
            insert_pos = start + return_match.start()
            return (
                source[:insert_pos]
                + "\n    __print_trace__();\n"
                + source[insert_pos:]
            )

        return (
            source[:closing_brace]
            + "    __print_trace__();\n"
            + source[closing_brace:]
        )

    # ── Shared: inject trace hooks into function bodies (text-based) ─

    def _inject_traces_text(
        self, source: str, fns: list[FunctionInfo], lang: str
    ) -> str:
        """Insert trace call/return hooks into function bodies.

        Works on the source text line-by-line. For each recursive function:
        1. Insert a trace_call at the top of the function body.
        2. Wrap every `return <expr>;` with a trace_return.
        """
        lines = source.split("\n")

        # Process functions in reverse order of start_line so line insertions
        # don't shift the positions of earlier functions.
        for fn in sorted(fns, key=lambda f: f.start_line, reverse=True):
            lines = self._inject_fn_traces(lines, fn, lang)

        return "\n".join(lines)

    def _inject_fn_traces(
        self, lines: list[str], fn: FunctionInfo, lang: str
    ) -> list[str]:
        result = list(lines)

        # Find the opening brace for this function
        brace_line_idx = None
        for i in range(fn.start_line - 1, min(fn.start_line + 3, len(result))):
            if "{" in result[i]:
                brace_line_idx = i
                break

        if brace_line_idx is None:
            return result

        # Determine indentation inside the function body
        body_indent = "    "
        for i in range(brace_line_idx + 1, min(brace_line_idx + 5, len(result))):
            stripped = result[i].strip()
            if stripped:
                body_indent = result[i][: len(result[i]) - len(result[i].lstrip())]
                break

        # Generate the trace_call hook
        if lang == "javascript":
            param_obj = ", ".join(f'"{p}": {p}' for p in fn.params)
            call_hook = (
                f'{body_indent}const __cid__ = __trace_call__("{fn.name}", '
                f'{{{param_obj}}}, {fn.start_line});'
            )
        elif lang == "java":
            map_entries = []
            for p in fn.params:
                map_entries.append(
                    f'{body_indent}    __args__.put("{p}", String.valueOf({p}));'
                )
            args_block = (
                f"{body_indent}java.util.Map<String,Object> __args__ = new java.util.LinkedHashMap<>();\n"
                + "\n".join(map_entries)
            )
            call_hook = (
                args_block + "\n"
                + f'{body_indent}int __cid__ = __traceCall__("{fn.name}", __args__, {fn.start_line});'
            )
        else:
            # C/C++ — only serialize scalar params that work with std::to_string.
            # Skip arrays, pointers, and string params.
            serializable = []
            for p in fn.params:
                clean = p.rstrip("*&")
                if "[" in p or "]" in p:
                    continue
                serializable.append(
                    f'{clean}=" + std::to_string({clean}) + "'
                )
            args_str = ", ".join(serializable)
            call_hook = (
                f'{body_indent}int __cid__ = __trace_call__("{fn.name}", "{args_str}", {fn.start_line});'
            )

        # Insert the call hook after the opening brace (split multi-line hooks)
        hook_lines = call_hook.split("\n")
        for offset, hl in enumerate(hook_lines):
            result.insert(brace_line_idx + 1 + offset, hl)

        # Find the closing brace for this function
        end_idx = self._find_closing_brace(result, brace_line_idx)

        # Wrap return statements within the function body
        i = brace_line_idx + 1 + len(hook_lines)
        while i < end_idx:
            stripped = result[i].strip()
            if self._is_return_statement(stripped, lang):
                indent = result[i][: len(result[i]) - len(result[i].lstrip())]
                replacement_lines = self._wrap_return(
                    stripped, indent, lang, i + 1
                ).split("\n")
                # Replace single line with multiple lines
                result[i : i + 1] = replacement_lines
                added = len(replacement_lines) - 1
                end_idx += added
                i += len(replacement_lines)
            else:
                i += 1

        return result

    @staticmethod
    def _is_return_statement(stripped: str, lang: str) -> bool:
        """Detect lines containing `return <expr>;`, including inline
        returns after if-conditions like `if (x) return y;`."""
        if "return " not in stripped:
            return False
        if not stripped.endswith(";"):
            return False
        # Pure return statement
        if stripped.startswith("return "):
            return True
        # Inline: `if (...) return expr;` — single-line if with return
        if re.match(r'^if\s*\(.*\)\s+return\s+', stripped):
            return True
        return False

    @staticmethod
    def _wrap_return(stripped: str, indent: str, lang: str, line_num: int) -> str:
        """Transform `return <expr>;` into temp var + trace + return.
        Handles both standalone returns and inline `if (...) return x;`."""
        inline_match = re.match(r'^(if\s*\([^)]*\))\s+return\s+(.+);$', stripped)
        if inline_match:
            condition = inline_match.group(1)
            expr = inline_match.group(2).strip()
            inner = indent + "    "
            if lang == "javascript":
                return (
                    f"{indent}{condition} {{\n"
                    f"{inner}const __ret__ = {expr};\n"
                    f"{inner}__trace_return__(__cid__, __ret__, {line_num});\n"
                    f"{inner}return __ret__;\n"
                    f"{indent}}}"
                )
            elif lang == "java":
                return (
                    f"{indent}{condition} {{\n"
                    f"{inner}var __ret__ = {expr};\n"
                    f"{inner}__traceReturn__(__cid__, __ret__, {line_num});\n"
                    f"{inner}return __ret__;\n"
                    f"{indent}}}"
                )
            else:
                return (
                    f"{indent}{condition} {{\n"
                    f"{inner}auto __ret__ = {expr};\n"
                    f"{inner}__trace_return__(__cid__, std::to_string(__ret__), {line_num});\n"
                    f"{inner}return __ret__;\n"
                    f"{indent}}}"
                )

        expr = stripped[7:].rstrip(";").strip()

        if lang == "javascript":
            return (
                f"{indent}const __ret__ = {expr};\n"
                f"{indent}__trace_return__(__cid__, __ret__, {line_num});\n"
                f"{indent}return __ret__;"
            )
        elif lang == "java":
            return (
                f"{indent}var __ret__ = {expr};\n"
                f"{indent}__traceReturn__(__cid__, __ret__, {line_num});\n"
                f"{indent}return __ret__;"
            )
        else:
            return (
                f"{indent}auto __ret__ = {expr};\n"
                f"{indent}__trace_return__(__cid__, std::to_string(__ret__), {line_num});\n"
                f"{indent}return __ret__;"
            )

    @staticmethod
    def _find_closing_brace(lines: list[str], start_idx: int) -> int:
        depth = 0
        for i in range(start_idx, len(lines)):
            line = lines[i] if isinstance(lines[i], str) else str(lines[i])
            depth += line.count("{") - line.count("}")
            if depth <= 0:
                return i
        return len(lines) - 1


class _PythonTraceTransformer(ast.NodeTransformer):
    """Rewrites Python AST to insert trace hooks into recursive functions."""

    def __init__(self, recursive_names: set[str]) -> None:
        self.recursive_names = recursive_names
        self._current_func: str | None = None

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:  # noqa: N802
        if node.name not in self.recursive_names:
            return node

        prev = self._current_func
        self._current_func = node.name

        params = [arg.arg for arg in node.args.args]
        args_dict = ast.Dict(
            keys=[ast.Constant(value=p) for p in params],
            values=[ast.Name(id=p, ctx=ast.Load()) for p in params],
        )

        call_hook = ast.Assign(
            targets=[ast.Name(id="__cid__", ctx=ast.Store())],
            value=ast.Call(
                func=ast.Name(id="__trace_call__", ctx=ast.Load()),
                args=[
                    ast.Constant(value=node.name),
                    args_dict,
                    ast.Constant(value=node.lineno),
                ],
                keywords=[],
            ),
            lineno=node.lineno,
        )

        self.generic_visit(node)
        node.body = self._instrument_body(node.body, node.name)
        node.body.insert(0, call_hook)

        self._current_func = prev
        return node

    def _instrument_body(
        self, body: list[ast.stmt], func_name: str
    ) -> list[ast.stmt]:
        new_body: list[ast.stmt] = []
        for stmt in body:
            if isinstance(stmt, ast.Return):
                ret_val = stmt.value if stmt.value else ast.Constant(value=None)

                decomposed = self._decompose_return(ret_val, stmt.lineno)
                new_body.extend(decomposed)

                final_val = (
                    ast.Name(id="__result__", ctx=ast.Load())
                    if decomposed
                    else ret_val
                )

                trace_ret = ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id="__trace_return__", ctx=ast.Load()),
                        args=[
                            ast.Name(id="__cid__", ctx=ast.Load()),
                            copy.deepcopy(final_val),
                            ast.Constant(value=stmt.lineno),
                        ],
                        keywords=[],
                    )
                )
                new_body.append(trace_ret)
                stmt.value = final_val
                new_body.append(stmt)

            elif isinstance(stmt, ast.If):
                trace_branch = ast.Expr(
                    value=ast.Call(
                        func=ast.Name(id="__trace_branch__", ctx=ast.Load()),
                        args=[
                            ast.Name(id="__cid__", ctx=ast.Load()),
                            ast.Constant(value="if"),
                            copy.deepcopy(stmt.test),
                            ast.Constant(value=stmt.lineno),
                        ],
                        keywords=[],
                    )
                )
                stmt.body = self._instrument_body(stmt.body, func_name)
                if stmt.orelse:
                    stmt.orelse = self._instrument_body(stmt.orelse, func_name)
                new_body.append(trace_branch)
                new_body.append(stmt)

            elif isinstance(stmt, ast.Assign):
                new_body.append(stmt)
                for target in stmt.targets:
                    if isinstance(target, ast.Name):
                        trace_assign = ast.Expr(
                            value=ast.Call(
                                func=ast.Name(
                                    id="__trace_assign__", ctx=ast.Load()
                                ),
                                args=[
                                    ast.Name(id="__cid__", ctx=ast.Load()),
                                    ast.Constant(value=target.id),
                                    ast.Name(id=target.id, ctx=ast.Load()),
                                    ast.Constant(value=stmt.lineno),
                                ],
                                keywords=[],
                            )
                        )
                        new_body.append(trace_assign)
            else:
                new_body.append(stmt)

        return new_body

    def _decompose_return(
        self, expr: ast.expr, lineno: int
    ) -> list[ast.stmt]:
        """Break apart `return f(x) + f(y)` into intermediate assignments."""
        if not isinstance(expr, ast.BinOp):
            return []

        has_call = lambda n: any(
            isinstance(child, ast.Call)
            for child in ast.walk(n)
        )
        if not (has_call(expr.left) or has_call(expr.right)):
            return []

        stmts: list[ast.stmt] = []
        counter = [0]

        def extract(node: ast.expr) -> ast.Name:
            counter[0] += 1
            var_name = f"__v{counter[0]}__"
            assign = ast.Assign(
                targets=[ast.Name(id=var_name, ctx=ast.Store())],
                value=node,
                lineno=lineno,
            )
            stmts.append(assign)
            trace = ast.Expr(
                value=ast.Call(
                    func=ast.Name(id="__trace_assign__", ctx=ast.Load()),
                    args=[
                        ast.Name(id="__cid__", ctx=ast.Load()),
                        ast.Constant(value=var_name),
                        ast.Name(id=var_name, ctx=ast.Load()),
                        ast.Constant(value=lineno),
                    ],
                    keywords=[],
                )
            )
            stmts.append(trace)
            return ast.Name(id=var_name, ctx=ast.Load())

        left_ref = extract(expr.left)
        right_ref = extract(expr.right)

        result_assign = ast.Assign(
            targets=[ast.Name(id="__result__", ctx=ast.Store())],
            value=ast.BinOp(left=left_ref, op=expr.op, right=right_ref),
            lineno=lineno,
        )
        stmts.append(result_assign)

        result_trace = ast.Expr(
            value=ast.Call(
                func=ast.Name(id="__trace_assign__", ctx=ast.Load()),
                args=[
                    ast.Name(id="__cid__", ctx=ast.Load()),
                    ast.Constant(value="__result__"),
                    ast.Name(id="__result__", ctx=ast.Load()),
                    ast.Constant(value=lineno),
                ],
                keywords=[],
            )
        )
        stmts.append(result_trace)

        return stmts
