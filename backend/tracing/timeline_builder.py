"""Timeline builder — transforms a flat event sequence into a structured
timeline suitable for the visualization scrubber.

Groups events into time steps, annotates them with call-stack depth,
and produces the data structure the frontend timeline component expects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .trace_collector import TraceEvent


@dataclass
class TimelineStep:
    """A single step in the execution timeline."""

    index: int
    event_type: str
    label: str
    call_id: int | None = None
    function: str = ""
    depth: int = 0
    line: int = 0
    args: dict[str, Any] = field(default_factory=dict)
    value: Any = None
    variable: str = ""
    call_stack: list[int] = field(default_factory=list)


@dataclass
class Timeline:
    steps: list[TimelineStep]
    total_steps: int = 0
    max_depth: int = 0


class TimelineBuilder:
    """Builds an ordered timeline from trace events."""

    def build(self, events: list[TraceEvent]) -> Timeline:
        steps: list[TimelineStep] = []
        call_stack: list[int] = []
        max_depth = 0

        for idx, evt in enumerate(events):
            if evt.event == "call":
                call_stack.append(evt.id or 0)
                max_depth = max(max_depth, len(call_stack))
                label = f"{evt.function}({self._format_args(evt.args)})"
            elif evt.event == "return":
                label = f"return {evt.value}"
            elif evt.event == "assign":
                label = f"{evt.variable} = {evt.value}"
            elif evt.event == "branch":
                label = f"{evt.branch_type}: {evt.condition}"
            else:
                label = evt.event

            step = TimelineStep(
                index=idx,
                event_type=evt.event,
                label=label,
                call_id=evt.id or evt.call_id,
                function=evt.function,
                depth=len(call_stack),
                line=evt.line,
                args=evt.args,
                value=evt.value,
                variable=evt.variable,
                call_stack=list(call_stack),
            )
            steps.append(step)

            if evt.event == "return" and call_stack:
                if call_stack[-1] == evt.id:
                    call_stack.pop()

        return Timeline(
            steps=steps,
            total_steps=len(steps),
            max_depth=max_depth,
        )

    @staticmethod
    def _format_args(args: dict[str, Any] | str) -> str:
        if not args:
            return ""
        if isinstance(args, str):
            return args
        parts = [f"{v}" for v in args.values()]
        return ", ".join(parts)
