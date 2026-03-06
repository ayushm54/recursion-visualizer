import { motion, AnimatePresence } from "framer-motion";
import { Layers } from "lucide-react";
import type { StackFrame } from "../types";

interface CallStackViewProps {
  callStack: StackFrame[];
  activeCallId: number | null;
}

export function CallStackView({ callStack, activeCallId }: CallStackViewProps) {
  return (
    <div className="flex h-1/2 flex-col overflow-hidden">
      <div
        className="flex items-center gap-2 border-b px-4 py-2"
        style={{
          borderColor: "var(--rv-border)",
          background: "var(--rv-surface-card)",
        }}
      >
        <Layers className="h-3.5 w-3.5" style={{ color: "var(--rv-text-faint)" }} />
        <span
          className="text-xs font-medium uppercase tracking-widest"
          style={{ color: "var(--rv-text-faint)" }}
        >
          Call Stack
        </span>
        <span
          className="ml-auto rounded-full px-2 py-0.5 text-[10px]"
          style={{
            background: "var(--rv-bg-tertiary)",
            color: "var(--rv-text-muted)",
          }}
        >
          {callStack.length} frame{callStack.length !== 1 ? "s" : ""}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto p-2">
        {callStack.length === 0 ? (
          <div
            className="flex h-full items-center justify-center text-xs"
            style={{ color: "var(--rv-text-faint)" }}
          >
            No active frames
          </div>
        ) : (
          <AnimatePresence mode="popLayout">
            {[...callStack].reverse().map((frame, idx) => (
              <motion.div
                key={frame.call_id}
                layout
                initial={{ opacity: 0, x: -12 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 12, scale: 0.95 }}
                transition={{ duration: 0.2 }}
                className="mb-1.5 rounded-lg border p-3 transition"
                style={{
                  borderColor:
                    frame.call_id === activeCallId
                      ? "rgba(99, 102, 241, 0.5)"
                      : "var(--rv-border)",
                  background:
                    frame.call_id === activeCallId
                      ? "rgba(99, 102, 241, 0.1)"
                      : "var(--rv-surface-card)",
                }}
              >
                <div className="flex items-center justify-between">
                  <span
                    className="font-mono text-sm font-semibold"
                    style={{ color: "var(--rv-text-primary)" }}
                  >
                    {frame.function}(
                    {Object.values(frame.args).join(", ")})
                  </span>
                  <span
                    className="rounded-full px-1.5 py-0.5 text-[9px] font-medium"
                    style={{
                      background: "var(--rv-bg-tertiary)",
                      color: "var(--rv-text-muted)",
                    }}
                  >
                    #{idx}
                  </span>
                </div>

                <div className="mt-2 space-y-0.5">
                  {Object.entries(frame.locals).map(([key, value]) => (
                    <div
                      key={key}
                      className="flex items-center gap-2 font-mono text-[11px]"
                    >
                      <span style={{ color: "var(--rv-accent)" }}>{key}</span>
                      <span style={{ color: "var(--rv-text-faint)" }}>=</span>
                      <span style={{ color: "var(--rv-text-primary)" }}>
                        {String(value)}
                      </span>
                    </div>
                  ))}
                </div>

                <div
                  className="mt-1.5 flex items-center gap-3 text-[10px]"
                  style={{ color: "var(--rv-text-faint)" }}
                >
                  <span>depth: {frame.depth}</span>
                  <span>line: {frame.line}</span>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        )}
      </div>
    </div>
  );
}
