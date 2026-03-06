import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Bug, Variable, Terminal, Scissors, X } from "lucide-react";
import type { SliceResult } from "../types";

type Tab = "variables" | "output" | "slice";

interface DebuggerPanelProps {
  variables: Record<string, string>;
  stdout: string;
  stderr: string;
  error: string | null;
  sliceResult: SliceResult | null;
  onClearSlice: () => void;
}

export function DebuggerPanel({
  variables,
  stdout,
  stderr,
  error,
  sliceResult,
  onClearSlice,
}: DebuggerPanelProps) {
  const [tab, setTab] = useState<Tab>("variables");

  const tabs: { id: Tab; label: string; icon: React.ReactNode }[] = [
    {
      id: "variables",
      label: "Variables",
      icon: <Variable className="h-3 w-3" />,
    },
    {
      id: "output",
      label: "Output",
      icon: <Terminal className="h-3 w-3" />,
    },
    {
      id: "slice",
      label: "Slice",
      icon: <Scissors className="h-3 w-3" />,
    },
  ];

  return (
    <div className="flex h-1/2 flex-col">
      <div
        className="flex items-center border-b"
        style={{
          borderColor: "var(--rv-border)",
          background: "var(--rv-surface-card)",
        }}
      >
        <div className="flex items-center gap-1.5 px-3 py-1">
          <Bug className="h-3.5 w-3.5" style={{ color: "var(--rv-text-faint)" }} />
          <span
            className="text-xs font-medium uppercase tracking-widest"
            style={{ color: "var(--rv-text-faint)" }}
          >
            Debug
          </span>
        </div>
        <div className="ml-auto flex">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`flex items-center gap-1.5 border-b-2 px-3 py-2 text-[11px] font-medium transition ${
                tab === t.id
                  ? "border-indigo-500 text-indigo-400"
                  : "border-transparent"
              }`}
              style={
                tab !== t.id
                  ? { color: "var(--rv-text-faint)" }
                  : undefined
              }
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-3">
        <AnimatePresence mode="wait">
          {tab === "variables" && (
            <motion.div
              key="variables"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="space-y-1"
            >
              {Object.keys(variables).length === 0 ? (
                <p className="text-xs" style={{ color: "var(--rv-text-faint)" }}>
                  No variables in scope
                </p>
              ) : (
                Object.entries(variables).map(([key, value]) => (
                  <div
                    key={key}
                    className="flex items-center justify-between rounded-md border px-3 py-2"
                    style={{
                      background: "var(--rv-bg-secondary)",
                      borderColor: "var(--rv-border)",
                    }}
                  >
                    <span
                      className="font-mono text-xs font-medium"
                      style={{ color: "var(--rv-accent)" }}
                    >
                      {key}
                    </span>
                    <span
                      className="font-mono text-xs font-medium"
                      style={{ color: "var(--rv-text-primary)" }}
                    >
                      {String(value)}
                    </span>
                  </div>
                ))
              )}
            </motion.div>
          )}

          {tab === "output" && (
            <motion.div
              key="output"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              {stdout ? (
                <pre
                  className="whitespace-pre-wrap rounded-md border p-3 font-mono text-xs"
                  style={{
                    background: "var(--rv-bg-secondary)",
                    borderColor: "var(--rv-border)",
                    color: "var(--rv-text-primary)",
                  }}
                >
                  {stdout}
                </pre>
              ) : (
                <p className="text-xs" style={{ color: "var(--rv-text-faint)" }}>
                  No output yet
                </p>
              )}
              {stderr && (
                <pre className="mt-2 whitespace-pre-wrap rounded-md bg-red-950/50 p-3 font-mono text-xs text-red-300">
                  {stderr}
                </pre>
              )}
              {error && (
                <pre className="mt-2 whitespace-pre-wrap rounded-md bg-red-950/50 p-3 font-mono text-xs text-red-300">
                  {error}
                </pre>
              )}
            </motion.div>
          )}

          {tab === "slice" && (
            <motion.div
              key="slice"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
            >
              {sliceResult ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-amber-400">
                      Dynamic Backward Slice
                    </span>
                    <button
                      onClick={onClearSlice}
                      className="rounded p-1 transition hover:opacity-80"
                      style={{ color: "var(--rv-text-faint)" }}
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <div
                    className="rounded-md p-3"
                    style={{ background: "var(--rv-bg-secondary)" }}
                  >
                    <div
                      className="text-[10px] font-medium uppercase tracking-wider"
                      style={{ color: "var(--rv-text-faint)" }}
                    >
                      Target Call ID
                    </div>
                    <div className="mt-1 font-mono text-sm text-amber-400">
                      {sliceResult.target_call_id}
                    </div>
                  </div>

                  <div
                    className="rounded-md p-3"
                    style={{ background: "var(--rv-bg-secondary)" }}
                  >
                    <div
                      className="text-[10px] font-medium uppercase tracking-wider"
                      style={{ color: "var(--rv-text-faint)" }}
                    >
                      Relevant Lines
                    </div>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {sliceResult.relevant_lines.map((line) => (
                        <span
                          key={line}
                          className="rounded bg-amber-500/20 px-1.5 py-0.5 font-mono text-[11px] text-amber-400"
                        >
                          L{line}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div
                    className="rounded-md p-3"
                    style={{ background: "var(--rv-bg-secondary)" }}
                  >
                    <div
                      className="text-[10px] font-medium uppercase tracking-wider"
                      style={{ color: "var(--rv-text-faint)" }}
                    >
                      Related Calls
                    </div>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {sliceResult.relevant_call_ids.map((id) => (
                        <span
                          key={id}
                          className="rounded bg-indigo-500/20 px-1.5 py-0.5 font-mono text-[11px] text-indigo-400"
                        >
                          #{id}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="flex flex-col items-center gap-2 py-6 text-center">
                  <Scissors className="h-6 w-6" style={{ color: "var(--rv-text-faint)" }} />
                  <p className="text-xs" style={{ color: "var(--rv-text-faint)" }}>
                    Right-click a tree node to compute its backward slice
                  </p>
                  <p className="text-[10px]" style={{ color: "var(--rv-text-faint)" }}>
                    Shows the minimal set of statements that produced the
                    return value
                  </p>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
