"""State reconstructor — rebuilds program state at any point in the
execution timeline by replaying trace events up to the target index.

Implements the event-sourcing model: state = reduce(events[:n]).
Reconstructs the call stack, local variables per frame, the recursion
tree, and the current highlighted line.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tracing.trace_collector import TraceEvent


@dataclass
class StackFrame:
    call_id: int
    function: str
    args: dict[str, Any]
    locals: dict[str, Any]
    depth: int
    line: int


@dataclass
class TreeNode:
    call_id: int
    label: str
    function: str
    args: dict[str, Any]
    return_value: Any = None
    depth: int = 0
    children: list[TreeNode] = field(default_factory=list)
    status: str = "waiting"  # "waiting" | "active" | "completed"


@dataclass
class ProgramState:
    """Complete program state at a single point in execution."""

    step_index: int
    current_line: int
    call_stack: list[StackFrame]
    recursion_tree: TreeNode | None
    active_call_id: int | None = None
    variables: dict[str, Any] = field(default_factory=dict)


class StateReconstructor:
    """Rebuilds full program state at any timeline step via event sourcing."""

    def reconstruct_at(
        self, events: list[TraceEvent], step_index: int
    ) -> ProgramState:
        call_stack: list[StackFrame] = []
        tree_nodes: dict[int, TreeNode] = {}
        root: TreeNode | None = None
        variables: dict[str, Any] = {}
        current_line = 0
        active_call_id: int | None = None

        for i, evt in enumerate(events[: step_index + 1]):
            if evt.event == "call":
                cid = evt.id or 0
                label = f"{evt.function}({self._fmt_args(evt.args)})"
                node = TreeNode(
                    call_id=cid,
                    label=label,
                    function=evt.function,
                    args=evt.args,
                    depth=evt.depth,
                    status="active",
                )
                tree_nodes[cid] = node

                if evt.parent and evt.parent in tree_nodes:
                    tree_nodes[evt.parent].children.append(node)
                elif root is None:
                    root = node

                frame = StackFrame(
                    call_id=cid,
                    function=evt.function,
                    args=evt.args,
                    locals=dict(evt.args),
                    depth=evt.depth,
                    line=evt.line,
                )
                call_stack.append(frame)
                active_call_id = cid
                current_line = evt.line

            elif evt.event == "return":
                cid = evt.id or 0
                if cid in tree_nodes:
                    tree_nodes[cid].return_value = evt.value
                    tree_nodes[cid].status = "completed"

                if call_stack and call_stack[-1].call_id == cid:
                    call_stack.pop()
                active_call_id = (
                    call_stack[-1].call_id if call_stack else None
                )
                current_line = evt.line

            elif evt.event == "assign":
                if call_stack:
                    call_stack[-1].locals[evt.variable] = evt.value
                variables[evt.variable] = evt.value
                current_line = evt.line

            elif evt.event == "branch":
                current_line = evt.line

        # Mark nodes that are still in the call stack as "active"
        active_ids = {f.call_id for f in call_stack}
        for nid, node in tree_nodes.items():
            if nid in active_ids:
                node.status = "active"
            elif node.status != "completed":
                node.status = "waiting"

        return ProgramState(
            step_index=step_index,
            current_line=current_line,
            call_stack=call_stack,
            recursion_tree=root,
            active_call_id=active_call_id,
            variables=variables,
        )

    @staticmethod
    def _fmt_args(args: dict[str, Any]) -> str:
        return ", ".join(f"{v}" for v in args.values())
