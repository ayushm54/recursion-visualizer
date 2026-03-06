"""Recursion Visualizer — FastAPI Backend

Exposes REST endpoints for:
- Code analysis (parse + instrument)
- Sandboxed execution
- Trace retrieval
- Deterministic replay (time-travel debugging)
- Dynamic program slicing
- Session management
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ast_engine import get_parser
from instrumentation import ASTInstrumenter
from execution import DockerRunner
from tracing import TraceCollector, SliceEngine, TimelineBuilder
from debugger import DeterministicReplayEngine

app = FastAPI(
    title="Recursion Visualizer API",
    version="1.0.0",
    description="AST-based code instrumentation, sandboxed execution, "
    "and deterministic time-travel debugging for recursive algorithms.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

instrumenter = ASTInstrumenter()
runner = DockerRunner()
collector = TraceCollector()
slice_engine = SliceEngine()
timeline_builder = TimelineBuilder()
replay_engine = DeterministicReplayEngine()

TEMPLATES: dict[str, dict[str, str]] = {
    "fibonacci": {
        "python": 'def fib(n):\n    if n <= 1:\n        return n\n    return fib(n-1) + fib(n-2)\n\nprint(fib(5))',
        "javascript": 'function fib(n) {\n    if (n <= 1) return n;\n    return fib(n-1) + fib(n-2);\n}\n\nconsole.log(fib(5));',
        "java": 'public class Solution {\n    static int fib(int n) {\n        if (n <= 1) return n;\n        return fib(n-1) + fib(n-2);\n    }\n    public static void main(String[] args) {\n        System.out.println(fib(5));\n    }\n}',
        "cpp": '#include <iostream>\nusing namespace std;\n\nint fib(int n) {\n    if (n <= 1) return n;\n    return fib(n-1) + fib(n-2);\n}\n\nint main() {\n    cout << fib(5) << endl;\n    return 0;\n}',
    },
    "factorial": {
        "python": 'def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n-1)\n\nprint(factorial(5))',
        "javascript": 'function factorial(n) {\n    if (n <= 1) return 1;\n    return n * factorial(n-1);\n}\n\nconsole.log(factorial(5));',
        "java": 'public class Solution {\n    static int factorial(int n) {\n        if (n <= 1) return 1;\n        return n * factorial(n-1);\n    }\n    public static void main(String[] args) {\n        System.out.println(factorial(5));\n    }\n}',
        "cpp": '#include <iostream>\nusing namespace std;\n\nint factorial(int n) {\n    if (n <= 1) return 1;\n    return n * factorial(n-1);\n}\n\nint main() {\n    cout << factorial(5) << endl;\n    return 0;\n}',
    },
    "merge_sort": {
        "python": 'def merge_sort(arr):\n    if len(arr) <= 1:\n        return arr\n    mid = len(arr) // 2\n    left = merge_sort(arr[:mid])\n    right = merge_sort(arr[mid:])\n    return merge(left, right)\n\ndef merge(left, right):\n    result = []\n    i = j = 0\n    while i < len(left) and j < len(right):\n        if left[i] <= right[j]:\n            result.append(left[i])\n            i += 1\n        else:\n            result.append(right[j])\n            j += 1\n    result.extend(left[i:])\n    result.extend(right[j:])\n    return result\n\nprint(merge_sort([38, 27, 43, 3, 9, 82, 10]))',
        "javascript": 'function mergeSort(arr) {\n    if (arr.length <= 1) return arr;\n    const mid = Math.floor(arr.length / 2);\n    const left = mergeSort(arr.slice(0, mid));\n    const right = mergeSort(arr.slice(mid));\n    return merge(left, right);\n}\n\nfunction merge(left, right) {\n    const result = [];\n    let i = 0, j = 0;\n    while (i < left.length && j < right.length) {\n        if (left[i] <= right[j]) result.push(left[i++]);\n        else result.push(right[j++]);\n    }\n    return result.concat(left.slice(i)).concat(right.slice(j));\n}\n\nconsole.log(mergeSort([38, 27, 43, 3, 9, 82, 10]));',
        "java": 'import java.util.Arrays;\n\npublic class Solution {\n    static int[] mergeSort(int[] arr) {\n        if (arr.length <= 1) return arr;\n        int mid = arr.length / 2;\n        int[] left = mergeSort(Arrays.copyOfRange(arr, 0, mid));\n        int[] right = mergeSort(Arrays.copyOfRange(arr, mid, arr.length));\n        return merge(left, right);\n    }\n\n    static int[] merge(int[] left, int[] right) {\n        int[] result = new int[left.length + right.length];\n        int i = 0, j = 0, k = 0;\n        while (i < left.length && j < right.length) {\n            if (left[i] <= right[j]) result[k++] = left[i++];\n            else result[k++] = right[j++];\n        }\n        while (i < left.length) result[k++] = left[i++];\n        while (j < right.length) result[k++] = right[j++];\n        return result;\n    }\n\n    public static void main(String[] args) {\n        int[] arr = {38, 27, 43, 3, 9, 82, 10};\n        System.out.println(Arrays.toString(mergeSort(arr)));\n    }\n}',
        "cpp": '#include <iostream>\n#include <vector>\nusing namespace std;\n\nvector<int> merge(vector<int> left, vector<int> right) {\n    vector<int> result;\n    int i = 0, j = 0;\n    while (i < left.size() && j < right.size()) {\n        if (left[i] <= right[j]) result.push_back(left[i++]);\n        else result.push_back(right[j++]);\n    }\n    while (i < left.size()) result.push_back(left[i++]);\n    while (j < right.size()) result.push_back(right[j++]);\n    return result;\n}\n\nvector<int> mergeSort(vector<int> arr) {\n    if (arr.size() <= 1) return arr;\n    int mid = arr.size() / 2;\n    vector<int> left(arr.begin(), arr.begin() + mid);\n    vector<int> right(arr.begin() + mid, arr.end());\n    return merge(mergeSort(left), mergeSort(right));\n}\n\nint main() {\n    vector<int> arr = {38, 27, 43, 3, 9, 82, 10};\n    vector<int> sorted = mergeSort(arr);\n    for (int x : sorted) cout << x << " ";\n    cout << endl;\n    return 0;\n}',
    },
    "tower_of_hanoi": {
        "python": 'def hanoi(n, source, target, auxiliary):\n    if n == 1:\n        return [(source, target)]\n    moves = []\n    moves.extend(hanoi(n-1, source, auxiliary, target))\n    moves.append((source, target))\n    moves.extend(hanoi(n-1, auxiliary, target, source))\n    return moves\n\nprint(hanoi(3, "A", "C", "B"))',
        "javascript": 'function hanoi(n, source, target, auxiliary) {\n    if (n === 1) return [[source, target]];\n    const moves = [];\n    moves.push(...hanoi(n-1, source, auxiliary, target));\n    moves.push([source, target]);\n    moves.push(...hanoi(n-1, auxiliary, target, source));\n    return moves;\n}\n\nconsole.log(hanoi(3, "A", "C", "B"));',
        "java": 'import java.util.ArrayList;\nimport java.util.List;\n\npublic class Solution {\n    static List<String> hanoi(int n, String source, String target, String auxiliary) {\n        List<String> moves = new ArrayList<>();\n        if (n == 1) {\n            moves.add(source + " -> " + target);\n            return moves;\n        }\n        moves.addAll(hanoi(n - 1, source, auxiliary, target));\n        moves.add(source + " -> " + target);\n        moves.addAll(hanoi(n - 1, auxiliary, target, source));\n        return moves;\n    }\n\n    public static void main(String[] args) {\n        System.out.println(hanoi(3, "A", "C", "B"));\n    }\n}',
        "cpp": '#include <iostream>\n#include <vector>\n#include <string>\nusing namespace std;\n\nvector<string> hanoi(int n, string source, string target, string auxiliary) {\n    vector<string> moves;\n    if (n == 1) {\n        moves.push_back(source + " -> " + target);\n        return moves;\n    }\n    vector<string> m1 = hanoi(n - 1, source, auxiliary, target);\n    moves.insert(moves.end(), m1.begin(), m1.end());\n    moves.push_back(source + " -> " + target);\n    vector<string> m2 = hanoi(n - 1, auxiliary, target, source);\n    moves.insert(moves.end(), m2.begin(), m2.end());\n    return moves;\n}\n\nint main() {\n    vector<string> result = hanoi(3, "A", "C", "B");\n    for (const string& m : result) cout << m << endl;\n    return 0;\n}',
    },
    "binary_search": {
        "python": 'def binary_search(arr, target, lo, hi):\n    if lo > hi:\n        return -1\n    mid = (lo + hi) // 2\n    if arr[mid] == target:\n        return mid\n    elif arr[mid] < target:\n        return binary_search(arr, target, mid + 1, hi)\n    else:\n        return binary_search(arr, target, lo, mid - 1)\n\narr = [1, 3, 5, 7, 9, 11, 13]\nprint(binary_search(arr, 7, 0, len(arr)-1))',
        "javascript": 'function binarySearch(arr, target, lo, hi) {\n    if (lo > hi) return -1;\n    const mid = Math.floor((lo + hi) / 2);\n    if (arr[mid] === target) return mid;\n    if (arr[mid] < target) return binarySearch(arr, target, mid + 1, hi);\n    return binarySearch(arr, target, lo, mid - 1);\n}\n\nconst arr = [1, 3, 5, 7, 9, 11, 13];\nconsole.log(binarySearch(arr, 7, 0, arr.length - 1));',
        "java": 'public class Solution {\n    static int binarySearch(int[] arr, int target, int lo, int hi) {\n        if (lo > hi) return -1;\n        int mid = (lo + hi) / 2;\n        if (arr[mid] == target) return mid;\n        if (arr[mid] < target) return binarySearch(arr, target, mid + 1, hi);\n        return binarySearch(arr, target, lo, mid - 1);\n    }\n\n    public static void main(String[] args) {\n        int[] arr = {1, 3, 5, 7, 9, 11, 13};\n        System.out.println(binarySearch(arr, 7, 0, arr.length - 1));\n    }\n}',
        "cpp": '#include <iostream>\nusing namespace std;\n\nint binarySearch(int arr[], int target, int lo, int hi) {\n    if (lo > hi) return -1;\n    int mid = (lo + hi) / 2;\n    if (arr[mid] == target) return mid;\n    if (arr[mid] < target) return binarySearch(arr, target, mid + 1, hi);\n    return binarySearch(arr, target, lo, mid - 1);\n}\n\nint main() {\n    int arr[] = {1, 3, 5, 7, 9, 11, 13};\n    cout << binarySearch(arr, 7, 0, 6) << endl;\n    return 0;\n}',
    },
}

# ── Session storage (in-memory) ───────────────────────────────────────

_sessions: dict[str, dict[str, Any]] = {}


# ── Request / Response models ────────────────────────────────────────


class ExecuteRequest(BaseModel):
    code: str = Field(..., min_length=1)
    language: str = Field(..., pattern="^(python|javascript|java|cpp|c)$")
    entry_args: str | None = None


class SliceRequest(BaseModel):
    session_id: str
    call_id: int


class ReplayRequest(BaseModel):
    session_id: str
    action: str = Field(..., pattern="^(forward|backward|jump_step|jump_call|jump_depth)$")
    value: int | None = None


# ── Endpoints ────────────────────────────────────────────────────────


@app.get("/api/templates")
async def get_templates() -> dict[str, Any]:
    return TEMPLATES


@app.get("/api/templates/{name}/{language}")
async def get_template(name: str, language: str) -> dict[str, str]:
    if name not in TEMPLATES:
        raise HTTPException(404, f"Template '{name}' not found")
    lang_map = TEMPLATES[name]
    if language not in lang_map:
        raise HTTPException(404, f"No {language} template for '{name}'")
    return {"code": lang_map[language], "language": language, "name": name}


@app.post("/api/analyze")
async def analyze_code(req: ExecuteRequest) -> dict[str, Any]:
    """Parse code, identify recursive functions, return AST analysis."""
    try:
        parser = get_parser(req.language)
        result = parser.parse(req.code)
        return {
            "language": result.language,
            "entry_function": result.entry_function,
            "functions": [
                {
                    "name": f.name,
                    "params": f.params,
                    "start_line": f.start_line,
                    "end_line": f.end_line,
                    "is_recursive": f.is_recursive,
                }
                for f in result.functions
            ],
        }
    except Exception as e:
        raise HTTPException(400, str(e))


@app.post("/api/execute")
async def execute_code(req: ExecuteRequest) -> dict[str, Any]:
    """Full pipeline: parse → instrument → execute → collect trace →
    build timeline → create replay session."""
    try:
        parser = get_parser(req.language)
        parse_result = parser.parse(req.code)
        instrumented = instrumenter.instrument(parse_result)
    except Exception as e:
        raise HTTPException(400, f"Instrumentation failed: {e}")

    exec_result = await runner.execute(instrumented, req.language)

    if exec_result.timed_out:
        raise HTTPException(408, "Execution timed out")

    trace = collector.collect(
        exec_result.stdout, exec_result.stderr, exec_result.exit_code
    )

    if trace.error and not trace.events:
        raise HTTPException(
            400,
            f"Execution error: {trace.error}\nstderr: {trace.stderr}",
        )

    timeline = timeline_builder.build(trace.events)

    session_id = str(uuid.uuid4())
    replay_session = replay_engine.create_session(session_id, trace.events)

    final_step = len(trace.events) - 1 if trace.events else 0
    initial_state = replay_engine.get_state_at(session_id, final_step)
    replay_engine.jump_to_step(session_id, final_step)

    _sessions[session_id] = {
        "events": trace.events,
        "timeline": timeline,
        "code": req.code,
        "language": req.language,
    }

    return {
        "session_id": session_id,
        "trace_events": [
            {
                "event": e.event,
                "id": e.id,
                "parent": e.parent,
                "call_id": e.call_id,
                "function": e.function,
                "args": e.args,
                "depth": e.depth,
                "line": e.line,
                "value": e.value,
                "variable": e.variable,
            }
            for e in trace.events
        ],
        "timeline": {
            "steps": [
                {
                    "index": s.index,
                    "event_type": s.event_type,
                    "label": s.label,
                    "call_id": s.call_id,
                    "function": s.function,
                    "depth": s.depth,
                    "line": s.line,
                    "call_stack": s.call_stack,
                }
                for s in timeline.steps
            ],
            "total_steps": timeline.total_steps,
            "max_depth": timeline.max_depth,
        },
        "initial_state": initial_state,
        "stdout": trace.stdout,
        "stderr": trace.stderr,
    }


@app.post("/api/replay")
async def replay_action(req: ReplayRequest) -> dict[str, Any]:
    """Time-travel debugging: step forward/backward, jump to frame."""
    session = replay_engine.get_session(req.session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    if req.action == "forward":
        return replay_engine.step_forward(req.session_id)
    elif req.action == "backward":
        return replay_engine.step_backward(req.session_id)
    elif req.action == "jump_step":
        if req.value is None:
            raise HTTPException(400, "value required for jump_step")
        return replay_engine.jump_to_step(req.session_id, req.value)
    elif req.action == "jump_call":
        if req.value is None:
            raise HTTPException(400, "value required for jump_call")
        return replay_engine.jump_to_call(req.session_id, req.value)
    elif req.action == "jump_depth":
        if req.value is None:
            raise HTTPException(400, "value required for jump_depth")
        return replay_engine.jump_to_depth(req.session_id, req.value)

    raise HTTPException(400, f"Unknown action: {req.action}")


@app.post("/api/slice")
async def compute_slice(req: SliceRequest) -> dict[str, Any]:
    """Compute dynamic backward slice for a specific call's return value."""
    if req.session_id not in _sessions:
        raise HTTPException(404, "Session not found")

    events = _sessions[req.session_id]["events"]
    program_slice = slice_engine.compute_slice_for_call(events, req.call_id)

    return {
        "target_call_id": req.call_id,
        "relevant_lines": sorted(program_slice.relevant_lines),
        "relevant_call_ids": sorted(
            cid for cid in program_slice.relevant_call_ids if cid is not None
        ),
        "relevant_event_indices": sorted(program_slice.relevant_event_indices),
    }


@app.get("/api/session/{session_id}")
async def get_session(session_id: str) -> dict[str, Any]:
    if session_id not in _sessions:
        raise HTTPException(404, "Session not found")
    sess = _sessions[session_id]
    return {
        "session_id": session_id,
        "language": sess["language"],
        "total_events": len(sess["events"]),
    }


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
