export type Language = "python" | "javascript" | "java" | "cpp" | "c";

export interface TraceEvent {
  event: "call" | "return" | "assign" | "branch";
  id?: number | null;
  parent?: number | null;
  call_id?: number | null;
  function: string;
  args: Record<string, string>;
  depth: number;
  line: number;
  value?: string | null;
  variable?: string;
}

export interface TimelineStep {
  index: number;
  event_type: string;
  label: string;
  call_id: number | null;
  function: string;
  depth: number;
  line: number;
  call_stack: number[];
}

export interface Timeline {
  steps: TimelineStep[];
  total_steps: number;
  max_depth: number;
}

export interface StackFrame {
  call_id: number;
  function: string;
  args: Record<string, string>;
  locals: Record<string, string>;
  depth: number;
  line: number;
}

export interface TreeNode {
  call_id: number;
  label: string;
  function: string;
  args: Record<string, string>;
  return_value: string | null;
  depth: number;
  status: "waiting" | "active" | "completed";
  children: TreeNode[];
}

export interface ProgramState {
  step_index: number;
  total_steps: number;
  current_line: number;
  active_call_id: number | null;
  variables: Record<string, string>;
  call_stack: StackFrame[];
  recursion_tree: TreeNode | null;
}

export interface ExecutionResponse {
  session_id: string;
  trace_events: TraceEvent[];
  timeline: Timeline;
  initial_state: ProgramState;
  stdout: string;
  stderr: string;
}

export interface SliceResult {
  target_call_id: number;
  relevant_lines: number[];
  relevant_call_ids: number[];
  relevant_event_indices: number[];
}
