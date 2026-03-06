"""Deterministic replay engine — provides time-travel debugging over
a recorded execution trace.

Once execution is recorded, all future interactions (step forward,
step backward, jump to frame, scrub) operate purely on the trace log.
No re-execution is ever needed.

Supports:
- step_forward / step_backward
- jump_to_step
- jump_to_call (by call_id)
- jump_to_depth (first event at a given recursion depth)
- get_state_at (reconstruct full state at any step)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from tracing.trace_collector import TraceEvent
from .state_reconstructor import ProgramState, StateReconstructor, TreeNode


@dataclass
class ReplaySession:
    """Holds the trace and current playback position."""

    events: list[TraceEvent]
    current_step: int = 0
    total_steps: int = 0


def _tree_to_dict(node: TreeNode | None) -> dict[str, Any] | None:
    if node is None:
        return None
    return {
        "call_id": node.call_id,
        "label": node.label,
        "function": node.function,
        "args": node.args,
        "return_value": node.return_value,
        "depth": node.depth,
        "status": node.status,
        "children": [_tree_to_dict(c) for c in node.children],
    }


def _frame_to_dict(frame: Any) -> dict[str, Any]:
    return {
        "call_id": frame.call_id,
        "function": frame.function,
        "args": frame.args,
        "locals": frame.locals,
        "depth": frame.depth,
        "line": frame.line,
    }


class DeterministicReplayEngine:
    """Replay engine that provides time-travel debugging from trace data."""

    def __init__(self) -> None:
        self.reconstructor = StateReconstructor()
        self._sessions: dict[str, ReplaySession] = {}

    def create_session(
        self, session_id: str, events: list[TraceEvent]
    ) -> ReplaySession:
        session = ReplaySession(
            events=events,
            current_step=0,
            total_steps=len(events),
        )
        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> ReplaySession | None:
        return self._sessions.get(session_id)

    def step_forward(self, session_id: str) -> dict[str, Any]:
        session = self._sessions[session_id]
        if session.current_step < session.total_steps - 1:
            session.current_step += 1
        return self._get_state_response(session)

    def step_backward(self, session_id: str) -> dict[str, Any]:
        session = self._sessions[session_id]
        if session.current_step > 0:
            session.current_step -= 1
        return self._get_state_response(session)

    def jump_to_step(self, session_id: str, step: int) -> dict[str, Any]:
        session = self._sessions[session_id]
        session.current_step = max(0, min(step, session.total_steps - 1))
        return self._get_state_response(session)

    def jump_to_call(self, session_id: str, call_id: int) -> dict[str, Any]:
        session = self._sessions[session_id]
        for i, evt in enumerate(session.events):
            if evt.event == "call" and evt.id == call_id:
                session.current_step = i
                break
        return self._get_state_response(session)

    def jump_to_depth(self, session_id: str, depth: int) -> dict[str, Any]:
        session = self._sessions[session_id]
        for i, evt in enumerate(session.events):
            if evt.event == "call" and evt.depth == depth:
                session.current_step = i
                break
        return self._get_state_response(session)

    def get_state_at(self, session_id: str, step: int) -> dict[str, Any]:
        session = self._sessions[session_id]
        safe_step = max(0, min(step, session.total_steps - 1))
        state = self.reconstructor.reconstruct_at(session.events, safe_step)
        return self._serialize_state(state, session)

    def _get_state_response(self, session: ReplaySession) -> dict[str, Any]:
        state = self.reconstructor.reconstruct_at(
            session.events, session.current_step
        )
        return self._serialize_state(state, session)

    @staticmethod
    def _serialize_state(
        state: ProgramState, session: ReplaySession
    ) -> dict[str, Any]:
        return {
            "step_index": state.step_index,
            "total_steps": session.total_steps,
            "current_line": state.current_line,
            "active_call_id": state.active_call_id,
            "variables": state.variables,
            "call_stack": [_frame_to_dict(f) for f in state.call_stack],
            "recursion_tree": _tree_to_dict(state.recursion_tree),
        }
