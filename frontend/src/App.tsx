import { useVisualizerStore } from "./hooks/useVisualizerStore";
import { useResizable } from "./hooks/useResizable";
import { CodeEditor } from "./components/CodeEditor";
import { RecursionTree } from "./components/RecursionTree";
import { CallStackView } from "./components/CallStackView";
import { TimelineControls } from "./components/TimelineControls";
import { DebuggerPanel } from "./components/DebuggerPanel";
import { Header } from "./components/Header";
import { ResizeHandle } from "./components/ResizeHandle";
import { motion, AnimatePresence } from "framer-motion";

export default function App() {
  const store = useVisualizerStore();
  const { state } = store;
  const editorResize = useResizable({
    initialWidth: 420,
    minWidth: 260,
    maxWidth: 800,
  });

  return (
    <div className="flex h-full flex-col overflow-hidden" style={{ background: "var(--rv-bg-primary)" }}>
      <Header
        language={state.language}
        onLanguageChange={store.setLanguage}
        onExecute={store.execute}
        isExecuting={state.isExecuting}
        onLoadTemplate={store.loadTemplate}
        hasSession={!!state.sessionId}
      />

      <div className="flex flex-1 overflow-hidden">
        {/* Left panel – Code editor (resizable) */}
        <div
          className="flex shrink-0 flex-col"
          style={{ width: editorResize.width }}
        >
          <CodeEditor
            code={state.code}
            language={state.language}
            onChange={store.setCode}
            highlightLine={state.programState?.current_line ?? null}
            sliceLines={
              state.sliceResult
                ? new Set(state.sliceResult.relevant_lines)
                : null
            }
          />
        </div>

        <ResizeHandle onMouseDown={editorResize.onMouseDown} />

        {/* Center panel – Recursion tree */}
        <div className="flex flex-1 flex-col overflow-hidden">
          <div className="flex-1 overflow-hidden">
            <RecursionTree
              tree={state.programState?.recursion_tree ?? null}
              activeCallId={state.programState?.active_call_id ?? null}
              sliceCallIds={
                state.sliceResult
                  ? new Set(state.sliceResult.relevant_call_ids)
                  : null
              }
              onNodeClick={(callId) => store.jumpToCall(callId)}
              onNodeRightClick={(callId) => store.computeSlice(callId)}
            />
          </div>

          {/* Bottom panel – Timeline */}
          <div className="border-t" style={{ borderColor: "var(--rv-border)" }}>
            <TimelineControls
              timeline={state.timeline}
              currentStep={state.programState?.step_index ?? 0}
              totalSteps={state.programState?.total_steps ?? 0}
              onStepForward={store.stepForward}
              onStepBackward={store.stepBackward}
              onJumpToStep={store.jumpToStep}
              isPlaying={state.isPlaying}
              onTogglePlay={store.setPlaying}
              sessionId={state.sessionId}
            />
          </div>
        </div>

        {/* Right panel – Call stack + debugger */}
        <div
          className="flex w-[320px] shrink-0 flex-col border-l"
          style={{ borderColor: "var(--rv-border)" }}
        >
          <CallStackView
            callStack={state.programState?.call_stack ?? []}
            activeCallId={state.programState?.active_call_id ?? null}
          />
          <div className="border-t" style={{ borderColor: "var(--rv-border)" }}>
            <DebuggerPanel
              variables={state.programState?.variables ?? {}}
              stdout={state.stdout}
              stderr={state.stderr}
              error={state.error}
              sliceResult={state.sliceResult}
              onClearSlice={store.clearSlice}
            />
          </div>
        </div>
      </div>

      <AnimatePresence>
        {state.error && (
          <motion.div
            initial={{ y: 60, opacity: 0 }}
            animate={{ y: 0, opacity: 1 }}
            exit={{ y: 60, opacity: 0 }}
            className="absolute bottom-4 left-1/2 z-50 -translate-x-1/2 rounded-lg border border-red-500/30 bg-red-950/90 px-6 py-3 text-sm text-red-200 shadow-xl backdrop-blur"
          >
            {state.error}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
