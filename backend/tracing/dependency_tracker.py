"""Dependency tracker — builds a variable dependency graph from trace events.

Tracks read/write relationships between variables across the execution
to enable dynamic program slicing. Each write records which variables
were read to produce the value, forming edges in the dependency DAG.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .trace_collector import TraceEvent


@dataclass
class DepNode:
    """A node in the dependency graph representing a variable write."""

    event_idx: int
    call_id: int | None
    variable: str
    value: Any
    line: int
    depends_on: list[int] = field(default_factory=list)


@dataclass
class DependencyGraph:
    nodes: list[DepNode]
    edges: list[tuple[int, int]]  # (from_idx, to_idx) — "depends on"

    def get_backward_slice(self, target_idx: int) -> set[int]:
        """Compute all nodes that the target transitively depends on."""
        visited: set[int] = set()
        stack = [target_idx]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            node = self.nodes[current]
            stack.extend(node.depends_on)
        return visited


class DependencyTracker:
    """Builds a dependency graph from an execution trace.

    Strategy:
    - Each "assign" event creates a DepNode.
    - Each "call" event's return value depends on the assignments
      within its body and the return values of child calls.
    - Each "return" event is linked to the most recent assignments
      in the same call frame.
    """

    def build_graph(self, events: list[TraceEvent]) -> DependencyGraph:
        nodes: list[DepNode] = []
        edges: list[tuple[int, int]] = []
        # Map (call_id, variable) → most recent node index
        var_map: dict[tuple[int | None, str], int] = {}
        # Map call_id → list of node indices for assigns in that call
        call_assigns: dict[int | None, list[int]] = {}

        for idx, evt in enumerate(events):
            if evt.event == "assign":
                deps = self._resolve_dependencies(evt, var_map)
                node = DepNode(
                    event_idx=idx,
                    call_id=evt.call_id,
                    variable=evt.variable,
                    value=evt.value,
                    line=evt.line,
                    depends_on=deps,
                )
                node_idx = len(nodes)
                nodes.append(node)
                for dep_idx in deps:
                    edges.append((node_idx, dep_idx))

                var_map[(evt.call_id, evt.variable)] = node_idx
                call_assigns.setdefault(evt.call_id, []).append(node_idx)

            elif evt.event == "return":
                deps = list(call_assigns.get(evt.id, []))
                node = DepNode(
                    event_idx=idx,
                    call_id=evt.id,
                    variable="__return__",
                    value=evt.value,
                    line=evt.line,
                    depends_on=deps,
                )
                node_idx = len(nodes)
                nodes.append(node)
                for dep_idx in deps:
                    edges.append((node_idx, dep_idx))
                var_map[(evt.id, "__return__")] = node_idx

            elif evt.event == "call":
                node = DepNode(
                    event_idx=idx,
                    call_id=evt.id,
                    variable="__call__",
                    value=evt.args,
                    line=evt.line,
                )
                nodes.append(node)

        return DependencyGraph(nodes=nodes, edges=edges)

    @staticmethod
    def _resolve_dependencies(
        evt: TraceEvent,
        var_map: dict[tuple[int | None, str], int],
    ) -> list[int]:
        """Find which previous assignments this event depends on.

        Heuristic: an assignment depends on the most recent writes to
        all variables in the same call frame that appeared before this
        event.
        """
        deps: list[int] = []
        for (cid, var), node_idx in var_map.items():
            if cid == evt.call_id and var != evt.variable:
                deps.append(node_idx)
        return deps
