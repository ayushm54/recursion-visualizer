import { useCallback, useReducer } from "react";
import type {
  ExecutionResponse,
  Language,
  ProgramState,
  SliceResult,
  Timeline,
  TraceEvent,
} from "../types";
import * as api from "../utils/api";

const DEFAULT_TEMPLATES: Record<string, Record<Language, string>> = {
  fibonacci: {
    python: `def fib(n):
    if n <= 1:
        return n
    return fib(n-1) + fib(n-2)

print(fib(5))`,
    javascript: `function fib(n) {
    if (n <= 1) return n;
    return fib(n-1) + fib(n-2);
}

console.log(fib(5));`,
    java: `public class Solution {
    static int fib(int n) {
        if (n <= 1) return n;
        return fib(n-1) + fib(n-2);
    }
    public static void main(String[] args) {
        System.out.println(fib(5));
    }
}`,
    cpp: `#include <iostream>
using namespace std;

int fib(int n) {
    if (n <= 1) return n;
    return fib(n-1) + fib(n-2);
}

int main() {
    cout << fib(5) << endl;
    return 0;
}`,
    c: `#include <stdio.h>

int fib(int n) {
    if (n <= 1) return n;
    return fib(n-1) + fib(n-2);
}

int main() {
    printf("%d\\n", fib(5));
    return 0;
}`,
  },
};

function getDefaultCode(language: Language): string {
  return DEFAULT_TEMPLATES.fibonacci[language] ?? DEFAULT_TEMPLATES.fibonacci.python;
}

interface State {
  code: string;
  language: Language;
  activeTemplate: string | null;
  sessionId: string | null;
  traceEvents: TraceEvent[];
  timeline: Timeline | null;
  programState: ProgramState | null;
  sliceResult: SliceResult | null;
  stdout: string;
  stderr: string;
  isExecuting: boolean;
  error: string | null;
  isPlaying: boolean;
}

type Action =
  | { type: "SET_CODE"; code: string }
  | { type: "SET_LANGUAGE"; language: Language; code: string }
  | { type: "LOAD_TEMPLATE"; code: string; template: string }
  | { type: "EXECUTION_START" }
  | { type: "EXECUTION_SUCCESS"; payload: ExecutionResponse }
  | { type: "EXECUTION_ERROR"; error: string }
  | { type: "SET_STATE"; state: ProgramState }
  | { type: "SET_SLICE"; slice: SliceResult | null }
  | { type: "SET_PLAYING"; playing: boolean }
  | { type: "SET_ERROR"; error: string | null };

const initialState: State = {
  code: getDefaultCode("python"),
  language: "python",
  activeTemplate: "fibonacci",
  sessionId: null,
  traceEvents: [],
  timeline: null,
  programState: null,
  sliceResult: null,
  stdout: "",
  stderr: "",
  isExecuting: false,
  error: null,
  isPlaying: false,
};

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "SET_CODE":
      return { ...state, code: action.code, activeTemplate: null };
    case "SET_LANGUAGE":
      return { ...state, language: action.language, code: action.code };
    case "LOAD_TEMPLATE":
      return { ...state, code: action.code, activeTemplate: action.template };
    case "EXECUTION_START":
      return {
        ...state,
        isExecuting: true,
        error: null,
        sliceResult: null,
      };
    case "EXECUTION_SUCCESS":
      return {
        ...state,
        isExecuting: false,
        sessionId: action.payload.session_id,
        traceEvents: action.payload.trace_events,
        timeline: action.payload.timeline,
        programState: action.payload.initial_state,
        stdout: action.payload.stdout,
        stderr: action.payload.stderr,
      };
    case "EXECUTION_ERROR":
      return {
        ...state,
        isExecuting: false,
        error: action.error,
      };
    case "SET_STATE":
      return { ...state, programState: action.state };
    case "SET_SLICE":
      return { ...state, sliceResult: action.slice };
    case "SET_PLAYING":
      return { ...state, isPlaying: action.playing };
    case "SET_ERROR":
      return { ...state, error: action.error };
    default:
      return state;
  }
}

export function useVisualizerStore() {
  const [state, dispatch] = useReducer(reducer, initialState);

  const setCode = useCallback((code: string) => {
    dispatch({ type: "SET_CODE", code });
  }, []);

  const setLanguage = useCallback(
    async (language: Language) => {
      if (state.activeTemplate) {
        try {
          const tpl = await api.getTemplate(state.activeTemplate, language);
          dispatch({ type: "SET_LANGUAGE", language, code: tpl.code });
        } catch {
          dispatch({ type: "SET_LANGUAGE", language, code: getDefaultCode(language) });
        }
      } else {
        dispatch({ type: "SET_LANGUAGE", language, code: getDefaultCode(language) });
      }
    },
    [state.activeTemplate],
  );

  const execute = useCallback(async () => {
    dispatch({ type: "EXECUTION_START" });
    try {
      const result = await api.executeCode(state.code, state.language);
      dispatch({ type: "EXECUTION_SUCCESS", payload: result });
    } catch (e: any) {
      const msg =
        e?.response?.data?.detail ?? e?.message ?? "Execution failed";
      dispatch({ type: "EXECUTION_ERROR", error: msg });
    }
  }, [state.code, state.language]);

  const stepForward = useCallback(async () => {
    if (!state.sessionId) return;
    try {
      const newState = await api.replayAction(state.sessionId, "forward");
      dispatch({ type: "SET_STATE", state: newState });
    } catch {
      /* noop */
    }
  }, [state.sessionId]);

  const stepBackward = useCallback(async () => {
    if (!state.sessionId) return;
    try {
      const newState = await api.replayAction(state.sessionId, "backward");
      dispatch({ type: "SET_STATE", state: newState });
    } catch {
      /* noop */
    }
  }, [state.sessionId]);

  const jumpToStep = useCallback(
    async (step: number) => {
      if (!state.sessionId) return;
      try {
        const newState = await api.replayAction(
          state.sessionId,
          "jump_step",
          step,
        );
        dispatch({ type: "SET_STATE", state: newState });
      } catch {
        /* noop */
      }
    },
    [state.sessionId],
  );

  const jumpToCall = useCallback(
    async (callId: number) => {
      if (!state.sessionId) return;
      try {
        const newState = await api.replayAction(
          state.sessionId,
          "jump_call",
          callId,
        );
        dispatch({ type: "SET_STATE", state: newState });
      } catch {
        /* noop */
      }
    },
    [state.sessionId],
  );

  const computeSlice = useCallback(
    async (callId: number) => {
      if (!state.sessionId) return;
      try {
        const slice = await api.computeSlice(state.sessionId, callId);
        dispatch({ type: "SET_SLICE", slice });
      } catch {
        /* noop */
      }
    },
    [state.sessionId],
  );

  const clearSlice = useCallback(() => {
    dispatch({ type: "SET_SLICE", slice: null });
  }, []);

  const setPlaying = useCallback((playing: boolean) => {
    dispatch({ type: "SET_PLAYING", playing });
  }, []);

  const loadTemplate = useCallback(
    async (name: string) => {
      try {
        const tpl = await api.getTemplate(name, state.language);
        dispatch({ type: "LOAD_TEMPLATE", code: tpl.code, template: name });
      } catch {
        /* noop */
      }
    },
    [state.language],
  );

  return {
    state,
    setCode,
    setLanguage,
    execute,
    stepForward,
    stepBackward,
    jumpToStep,
    jumpToCall,
    computeSlice,
    clearSlice,
    setPlaying,
    loadTemplate,
  };
}
