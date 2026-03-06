import { useCallback, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import {
  SkipBack,
  SkipForward,
  Play,
  Pause,
  ChevronsLeft,
  ChevronsRight,
} from "lucide-react";
import type { Timeline } from "../types";
import { useTheme } from "../hooks/useTheme";

interface TimelineControlsProps {
  timeline: Timeline | null;
  currentStep: number;
  totalSteps: number;
  onStepForward: () => void;
  onStepBackward: () => void;
  onJumpToStep: (step: number) => void;
  isPlaying: boolean;
  onTogglePlay: (playing: boolean) => void;
  sessionId: string | null;
}

export function TimelineControls({
  timeline,
  currentStep,
  totalSteps,
  onStepForward,
  onStepBackward,
  onJumpToStep,
  isPlaying,
  onTogglePlay,
  sessionId,
}: TimelineControlsProps) {
  const intervalRef = useRef<number | null>(null);
  const { isDark } = useTheme();

  useEffect(() => {
    if (isPlaying && sessionId) {
      intervalRef.current = window.setInterval(() => {
        onStepForward();
      }, 600);
    }
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [isPlaying, sessionId, onStepForward]);

  useEffect(() => {
    if (currentStep >= totalSteps - 1 && isPlaying) {
      onTogglePlay(false);
    }
  }, [currentStep, totalSteps, isPlaying, onTogglePlay]);

  const handleSliderChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onJumpToStep(parseInt(e.target.value, 10));
    },
    [onJumpToStep],
  );

  const currentEvent = timeline?.steps[currentStep];
  const hasSession = !!sessionId && totalSteps > 0;

  const callMarker = isDark ? "#818cf8" : "#6366f1";
  const returnMarker = isDark ? "#34d399" : "#10b981";
  const otherMarker = isDark ? "#52525b" : "#d4d4d8";

  return (
    <div className="px-4 py-3" style={{ background: "var(--rv-bg-primary)" }}>
      <div className="mb-2 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span
            className="text-xs font-medium uppercase tracking-widest"
            style={{ color: "var(--rv-text-faint)" }}
          >
            Timeline
          </span>
          {hasSession && (
            <span
              className="rounded px-2 py-0.5 text-[10px]"
              style={{
                background: "var(--rv-bg-tertiary)",
                color: "var(--rv-text-muted)",
              }}
            >
              {currentStep + 1} / {totalSteps}
            </span>
          )}
        </div>

        {currentEvent && (
          <div className="flex items-center gap-2">
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                currentEvent.event_type === "call"
                  ? "bg-indigo-500/20 text-indigo-400"
                  : currentEvent.event_type === "return"
                    ? "bg-emerald-500/20 text-emerald-500"
                    : currentEvent.event_type === "assign"
                      ? "bg-amber-500/20 text-amber-500"
                      : ""
              }`}
              style={
                !["call", "return", "assign"].includes(currentEvent.event_type)
                  ? {
                      background: "var(--rv-bg-tertiary)",
                      color: "var(--rv-text-secondary)",
                    }
                  : undefined
              }
            >
              {currentEvent.event_type}
            </span>
            <span
              className="max-w-[300px] truncate font-mono text-xs"
              style={{ color: "var(--rv-text-muted)" }}
            >
              {currentEvent.label}
            </span>
          </div>
        )}
      </div>

      <div className="flex items-center gap-3">
        <div className="flex items-center gap-1">
          <button
            onClick={() => onJumpToStep(0)}
            disabled={!hasSession}
            className="rounded-md p-1.5 transition disabled:opacity-30 hover:opacity-80"
            style={{ color: "var(--rv-text-muted)" }}
          >
            <ChevronsLeft className="h-4 w-4" />
          </button>
          <button
            onClick={onStepBackward}
            disabled={!hasSession}
            className="rounded-md p-1.5 transition disabled:opacity-30 hover:opacity-80"
            style={{ color: "var(--rv-text-muted)" }}
          >
            <SkipBack className="h-4 w-4" />
          </button>

          <motion.button
            whileTap={{ scale: 0.92 }}
            onClick={() => onTogglePlay(!isPlaying)}
            disabled={!hasSession}
            className="rounded-lg bg-indigo-600 p-2 text-white shadow-lg shadow-indigo-500/20 transition disabled:opacity-30 hover:bg-indigo-500"
          >
            {isPlaying ? (
              <Pause className="h-4 w-4" />
            ) : (
              <Play className="h-4 w-4" />
            )}
          </motion.button>

          <button
            onClick={onStepForward}
            disabled={!hasSession}
            className="rounded-md p-1.5 transition disabled:opacity-30 hover:opacity-80"
            style={{ color: "var(--rv-text-muted)" }}
          >
            <SkipForward className="h-4 w-4" />
          </button>
          <button
            onClick={() => onJumpToStep(totalSteps - 1)}
            disabled={!hasSession}
            className="rounded-md p-1.5 transition disabled:opacity-30 hover:opacity-80"
            style={{ color: "var(--rv-text-muted)" }}
          >
            <ChevronsRight className="h-4 w-4" />
          </button>
        </div>

        <div className="relative flex-1">
          <input
            type="range"
            min={0}
            max={Math.max(0, totalSteps - 1)}
            value={currentStep}
            onChange={handleSliderChange}
            disabled={!hasSession}
            className="w-full cursor-pointer accent-indigo-500 disabled:cursor-default disabled:opacity-30"
          />
          {hasSession && timeline && (
            <div className="pointer-events-none absolute bottom-0 left-0 right-0 flex h-1.5">
              {timeline.steps.map((step, i) => (
                <div
                  key={i}
                  className="absolute h-1.5 w-0.5 rounded-full"
                  style={{
                    left: `${(i / Math.max(1, totalSteps - 1)) * 100}%`,
                    backgroundColor:
                      step.event_type === "call"
                        ? callMarker
                        : step.event_type === "return"
                          ? returnMarker
                          : otherMarker,
                    opacity: i === currentStep ? 1 : 0.4,
                  }}
                />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
