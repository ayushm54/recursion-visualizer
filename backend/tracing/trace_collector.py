"""Trace collector — parses raw execution output and builds structured
trace event sequences.

Extracts the JSON trace payload from between __TRACE_START__ and
__TRACE_END__ markers in program stdout, then normalises the events
into the canonical TraceEvent format used by all downstream systems.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class TraceEvent:
    """Canonical representation of a single trace event."""

    event: str  # "call" | "return" | "assign" | "branch"
    id: int | None = None
    parent: int | None = None
    call_id: int | None = None
    function: str = ""
    args: dict[str, Any] = field(default_factory=dict)
    depth: int = 0
    line: int = 0
    value: Any = None
    variable: str = ""
    branch_type: str = ""
    condition: str = ""
    timestamp: int = 0


@dataclass
class ExecutionTrace:
    events: list[TraceEvent]
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0
    error: str | None = None


class TraceCollector:
    """Parses execution output and produces an ExecutionTrace."""

    def collect(self, stdout: str, stderr: str = "", exit_code: int = 0) -> ExecutionTrace:
        events = self._extract_events(stdout)
        clean_stdout = self._strip_trace_markers(stdout)
        error = stderr.strip() if exit_code != 0 else None

        return ExecutionTrace(
            events=events,
            stdout=clean_stdout,
            stderr=stderr,
            exit_code=exit_code,
            error=error,
        )

    def _extract_events(self, output: str) -> list[TraceEvent]:
        start_marker = "__TRACE_START__"
        end_marker = "__TRACE_END__"

        start_idx = output.find(start_marker)
        end_idx = output.find(end_marker)

        if start_idx == -1 or end_idx == -1:
            return []

        json_str = output[start_idx + len(start_marker) : end_idx].strip()
        try:
            raw_events = json.loads(json_str)
        except json.JSONDecodeError:
            return []

        return [self._parse_event(e) for e in raw_events]

    def _parse_event(self, raw: dict[str, Any]) -> TraceEvent:
        raw_args = raw.get("args", {})
        if isinstance(raw_args, str):
            # C/C++ sends args as a flat string like "n=5, m=3"
            args_dict: dict[str, Any] = {}
            if raw_args:
                for part in raw_args.split(", "):
                    if "=" in part:
                        k, v = part.split("=", 1)
                        args_dict[k.strip()] = v.strip()
                    else:
                        args_dict[part] = part
            raw_args = args_dict

        return TraceEvent(
            event=raw.get("event", ""),
            id=raw.get("id"),
            parent=raw.get("parent"),
            call_id=raw.get("call_id"),
            function=raw.get("function", ""),
            args=raw_args,
            depth=raw.get("depth", 0),
            line=raw.get("line", 0),
            value=raw.get("value"),
            variable=raw.get("variable", ""),
            branch_type=raw.get("branch_type", ""),
            condition=raw.get("condition", ""),
            timestamp=raw.get("timestamp", 0),
        )

    @staticmethod
    def _strip_trace_markers(output: str) -> str:
        lines = output.split("\n")
        result = []
        inside_trace = False
        for line in lines:
            if "__TRACE_START__" in line:
                inside_trace = True
                continue
            if "__TRACE_END__" in line:
                inside_trace = False
                continue
            if not inside_trace:
                result.append(line)
        return "\n".join(result).strip()
