import { motion } from "framer-motion";
import {
  Play,
  Loader2,
  ChevronDown,
  GitBranch,
  Sun,
  Moon,
} from "lucide-react";
import { useState, useRef, useEffect } from "react";
import type { Language } from "../types";
import { useTheme } from "../hooks/useTheme";

const LANGUAGES: { value: Language; label: string }[] = [
  { value: "python", label: "Python" },
  { value: "javascript", label: "JavaScript" },
  { value: "java", label: "Java" },
  { value: "cpp", label: "C++" },
];

const TEMPLATES = [
  { value: "fibonacci", label: "Fibonacci" },
  { value: "factorial", label: "Factorial" },
  { value: "merge_sort", label: "Merge Sort" },
  { value: "tower_of_hanoi", label: "Tower of Hanoi" },
  { value: "binary_search", label: "Binary Search" },
];

interface HeaderProps {
  language: Language;
  onLanguageChange: (lang: Language) => void;
  onExecute: () => void;
  isExecuting: boolean;
  onLoadTemplate: (name: string) => void;
  hasSession: boolean;
}

export function Header({
  language,
  onLanguageChange,
  onExecute,
  isExecuting,
  onLoadTemplate,
  hasSession,
}: HeaderProps) {
  const [templateOpen, setTemplateOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const { theme, toggle, isDark } = useTheme();

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (
        dropdownRef.current &&
        !dropdownRef.current.contains(e.target as Node)
      ) {
        setTemplateOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  return (
    <header
      className="relative z-50 flex h-14 items-center justify-between border-b px-4 backdrop-blur transition-colors"
      style={{
        background: "var(--rv-surface-header)",
        borderColor: "var(--rv-border)",
      }}
    >
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <GitBranch className="h-5 w-5 text-indigo-400" />
          <span
            className="text-lg font-bold tracking-tight"
            style={{ color: "var(--rv-text-primary)" }}
          >
            Recursion Visualizer
          </span>
        </div>

        <div
          className="ml-6 h-6 w-px"
          style={{ background: "var(--rv-border-subtle)" }}
        />

        <select
          value={language}
          onChange={(e) => onLanguageChange(e.target.value as Language)}
          className="rounded-md border px-3 py-1.5 text-sm outline-none transition hover:opacity-80 focus:border-indigo-500"
          style={{
            borderColor: "var(--rv-border-subtle)",
            background: "var(--rv-bg-tertiary)",
            color: "var(--rv-text-primary)",
          }}
        >
          {LANGUAGES.map((l) => (
            <option key={l.value} value={l.value}>
              {l.label}
            </option>
          ))}
        </select>

        <div className="relative" ref={dropdownRef}>
          <button
            onClick={() => setTemplateOpen(!templateOpen)}
            className="flex items-center gap-1 rounded-md border px-3 py-1.5 text-sm transition hover:opacity-80"
            style={{
              borderColor: "var(--rv-border-subtle)",
              background: "var(--rv-bg-tertiary)",
              color: "var(--rv-text-secondary)",
            }}
          >
            Templates <ChevronDown className="h-3.5 w-3.5" />
          </button>

          {templateOpen && (
            <motion.div
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              className="absolute left-0 top-full z-50 mt-1 w-48 overflow-hidden rounded-lg border shadow-xl"
              style={{
                borderColor: "var(--rv-border-subtle)",
                background: "var(--rv-bg-secondary)",
              }}
            >
              {TEMPLATES.map((t) => (
                <button
                  key={t.value}
                  onClick={() => {
                    onLoadTemplate(t.value);
                    setTemplateOpen(false);
                  }}
                  className="block w-full px-4 py-2 text-left text-sm transition hover:opacity-80"
                  style={{ color: "var(--rv-text-secondary)" }}
                  onMouseEnter={(e) =>
                    (e.currentTarget.style.background =
                      "var(--rv-bg-tertiary)")
                  }
                  onMouseLeave={(e) =>
                    (e.currentTarget.style.background = "transparent")
                  }
                >
                  {t.label}
                </button>
              ))}
            </motion.div>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3">
        {hasSession && (
          <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-400">
            Session Active
          </span>
        )}

        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={toggle}
          className="rounded-lg border p-2 transition hover:opacity-80"
          style={{
            borderColor: "var(--rv-border-subtle)",
            background: "var(--rv-bg-tertiary)",
            color: "var(--rv-text-secondary)",
          }}
          title={isDark ? "Switch to light mode" : "Switch to dark mode"}
        >
          <motion.div
            key={theme}
            initial={{ rotate: -30, opacity: 0 }}
            animate={{ rotate: 0, opacity: 1 }}
            transition={{ duration: 0.2 }}
          >
            {isDark ? (
              <Sun className="h-4 w-4" />
            ) : (
              <Moon className="h-4 w-4" />
            )}
          </motion.div>
        </motion.button>

        <motion.button
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={onExecute}
          disabled={isExecuting}
          className="flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2 text-sm font-semibold text-white shadow-lg shadow-indigo-500/20 transition disabled:opacity-50 hover:bg-indigo-500"
        >
          {isExecuting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Executing…
            </>
          ) : (
            <>
              <Play className="h-4 w-4" />
              Run & Visualize
            </>
          )}
        </motion.button>
      </div>
    </header>
  );
}
