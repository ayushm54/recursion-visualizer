# Recursion Visualizer

A full-stack algorithm visualization platform with advanced debugging capabilities. Paste recursive code in Python, JavaScript, Java, or C/C++ and watch the execution unfold as an interactive recursion tree with time-travel debugging.

## Architecture

```
User Code → AST Parser → Instrumentation Engine → Execution Sandbox
    → Trace Collector → Dynamic Slice Generator → Replay Engine
    → Timeline Builder → Visualization Engine
```

### System Components

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Frontend** | React, TypeScript, Vite, TailwindCSS, D3.js, Framer Motion | 4-panel visualization UI |
| **Backend** | Python FastAPI | AST analysis, instrumentation, orchestration |
| **Sandbox** | Docker containers | Isolated code execution with resource limits |
| **AST Parsers** | Python `ast`, regex-based (JS/Java/C++) | Source code analysis |

### Key Features

- **AST-based instrumentation** — Transforms code via AST rewriting (not regex) to insert trace hooks
- **Dynamic program slicing** — Right-click any tree node to see only the statements that produced its return value
- **Deterministic replay engine** — Execution is recorded once; all visualization is replayed from the trace log
- **Time-travel debugging** — Step forward, backward, jump to any frame, scrub through the timeline
- **4-panel synchronized UI** — Code editor, recursion tree, call stack, execution timeline

## Quick Start

### Using Docker Compose (recommended)

```bash
# Build sandbox images first
docker compose --profile sandbox build

# Start the application
docker compose up --build
```

The frontend will be available at `http://localhost:5173` and the backend API at `http://localhost:8000`.

### Local Development (without Docker)

**Backend:**

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

## Usage

1. Select a programming language from the dropdown
2. Write or paste recursive code, or choose a template (Fibonacci, Factorial, Merge Sort, etc.)
3. Click **Run & Visualize**
4. Use the timeline controls to step through execution
5. Click tree nodes to jump to that execution point
6. Right-click tree nodes to compute a dynamic backward slice

## Project Structure

```
recursion-visualizer/
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── CodeEditor.tsx        # Monaco editor with line highlighting
│       │   ├── RecursionTree.tsx      # D3.js tree visualization
│       │   ├── CallStackView.tsx      # Animated call stack frames
│       │   ├── TimelineControls.tsx   # Scrubber + playback controls
│       │   ├── DebuggerPanel.tsx      # Variables, output, slice info
│       │   └── Header.tsx            # Language selector, templates, run button
│       ├── hooks/
│       │   └── useVisualizerStore.ts  # State management + API integration
│       ├── types/
│       │   └── index.ts              # TypeScript interfaces
│       └── utils/
│           └── api.ts                # HTTP client
├── backend/
│   ├── main.py                       # FastAPI application
│   ├── ast_engine/                   # Language-specific AST parsers
│   │   ├── python_ast_parser.py      # Python ast module
│   │   ├── js_ast_parser.py          # JavaScript function extraction
│   │   ├── java_ast_parser.py        # Java method extraction
│   │   └── cpp_ast_parser.py         # C/C++ function extraction
│   ├── instrumentation/
│   │   └── ast_instrumenter.py       # AST rewriting + trace hook injection
│   ├── execution/
│   │   └── docker_runner.py          # Docker sandbox with resource limits
│   ├── tracing/
│   │   ├── trace_collector.py        # Parse execution output → trace events
│   │   ├── dependency_tracker.py     # Variable dependency graph
│   │   ├── slice_engine.py           # Dynamic backward slicing
│   │   └── timeline_builder.py       # Event → timeline step conversion
│   └── debugger/
│       ├── deterministic_replay_engine.py  # Time-travel replay
│       └── state_reconstructor.py          # Event-sourced state rebuild
└── docker/
    ├── python/Dockerfile
    ├── node/Dockerfile
    ├── java/Dockerfile
    └── cpp/Dockerfile
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/templates` | List all code templates |
| `GET` | `/api/templates/{name}/{lang}` | Get specific template |
| `POST` | `/api/analyze` | Parse code, detect recursive functions |
| `POST` | `/api/execute` | Full pipeline: instrument → execute → trace → timeline |
| `POST` | `/api/replay` | Time-travel: forward, backward, jump_step, jump_call, jump_depth |
| `POST` | `/api/slice` | Compute dynamic backward slice for a call |
| `GET` | `/api/session/{id}` | Get session metadata |

## Trace Event Model

All execution produces deterministic trace events:

```json
{"event": "call", "id": 1, "parent": null, "function": "fib", "args": {"n": "4"}, "depth": 0, "line": 3}
{"event": "assign", "call_id": 1, "variable": "a", "value": "3", "line": 7}
{"event": "return", "id": 1, "value": "3", "line": 9}
```

## Sandbox Security

Docker containers enforce:
- CPU limits (50% of one core)
- Memory limits (128MB)
- Process limits (64 PIDs)
- No network access
- Read-only filesystem
- 30-second timeout
