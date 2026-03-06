"""Dynamic program slice engine.

Computes the minimal set of trace events (statements) that influence
a particular value — typically a return value that the user clicks on
in the visualization.

Uses backward slicing from the target event through the dependency
graph to identify the relevant subset of the execution trace.
"""

from __future__ import annotations

from dataclasses import dataclass

from .dependency_tracker import DependencyGraph, DependencyTracker
from .trace_collector import TraceEvent


@dataclass
class ProgramSlice:
    """The result of a dynamic program slice computation."""

    target_event_idx: int
    relevant_event_indices: set[int]
    relevant_lines: set[int]
    relevant_call_ids: set[int | None]


class SliceEngine:
    """Computes dynamic backward slices from execution traces."""

    def __init__(self) -> None:
        self.tracker = DependencyTracker()

    def compute_slice(
        self,
        events: list[TraceEvent],
        target_event_idx: int,
    ) -> ProgramSlice:
        graph = self.tracker.build_graph(events)

        target_node_idx = self._find_graph_node(graph, target_event_idx)
        if target_node_idx is None:
            return ProgramSlice(
                target_event_idx=target_event_idx,
                relevant_event_indices={target_event_idx},
                relevant_lines={events[target_event_idx].line},
                relevant_call_ids=set(),
            )

        reachable = graph.get_backward_slice(target_node_idx)

        relevant_events: set[int] = set()
        relevant_lines: set[int] = set()
        relevant_calls: set[int | None] = set()

        for node_idx in reachable:
            node = graph.nodes[node_idx]
            relevant_events.add(node.event_idx)
            relevant_lines.add(events[node.event_idx].line)
            relevant_calls.add(node.call_id)

        return ProgramSlice(
            target_event_idx=target_event_idx,
            relevant_event_indices=relevant_events,
            relevant_lines=relevant_lines,
            relevant_call_ids=relevant_calls,
        )

    @staticmethod
    def _find_graph_node(graph: DependencyGraph, event_idx: int) -> int | None:
        for i, node in enumerate(graph.nodes):
            if node.event_idx == event_idx:
                return i
        return None

    def compute_slice_for_call(
        self,
        events: list[TraceEvent],
        call_id: int,
    ) -> ProgramSlice:
        """Compute slice for a specific function call's return value."""
        for idx, evt in enumerate(events):
            if evt.event == "return" and evt.id == call_id:
                return self.compute_slice(events, idx)

        return ProgramSlice(
            target_event_idx=0,
            relevant_event_indices=set(),
            relevant_lines=set(),
            relevant_call_ids=set(),
        )
