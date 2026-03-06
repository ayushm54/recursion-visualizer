import Editor, { type OnMount } from "@monaco-editor/react";
import { useCallback, useRef, useEffect } from "react";
import type { Language } from "../types";
import { useTheme } from "../hooks/useTheme";

const LANG_MAP: Record<Language, string> = {
  python: "python",
  javascript: "javascript",
  java: "java",
  cpp: "cpp",
  c: "c",
};

interface CodeEditorProps {
  code: string;
  language: Language;
  onChange: (code: string) => void;
  highlightLine: number | null;
  sliceLines: Set<number> | null;
}

export function CodeEditor({
  code,
  language,
  onChange,
  highlightLine,
  sliceLines,
}: CodeEditorProps) {
  const editorRef = useRef<any>(null);
  const monacoRef = useRef<any>(null);
  const decorationsRef = useRef<string[]>([]);
  const { isDark } = useTheme();

  const handleMount: OnMount = useCallback((editor, monaco) => {
    editorRef.current = editor;
    monacoRef.current = monaco;

    monaco.editor.defineTheme("recursion-dark", {
      base: "vs-dark",
      inherit: true,
      rules: [
        { token: "comment", foreground: "6b7280" },
        { token: "keyword", foreground: "c084fc" },
        { token: "string", foreground: "34d399" },
        { token: "number", foreground: "f59e0b" },
        { token: "type", foreground: "60a5fa" },
      ],
      colors: {
        "editor.background": "#09090b",
        "editor.foreground": "#e4e4e7",
        "editorLineNumber.foreground": "#52525b",
        "editorLineNumber.activeForeground": "#a1a1aa",
        "editor.lineHighlightBackground": "#27272a",
        "editor.selectionBackground": "#4f46e530",
        "editorCursor.foreground": "#818cf8",
      },
    });

    monaco.editor.defineTheme("recursion-light", {
      base: "vs",
      inherit: true,
      rules: [
        { token: "comment", foreground: "6b7280" },
        { token: "keyword", foreground: "7c3aed" },
        { token: "string", foreground: "059669" },
        { token: "number", foreground: "d97706" },
        { token: "type", foreground: "2563eb" },
      ],
      colors: {
        "editor.background": "#ffffff",
        "editor.foreground": "#18181b",
        "editorLineNumber.foreground": "#a1a1aa",
        "editorLineNumber.activeForeground": "#52525b",
        "editor.lineHighlightBackground": "#f4f4f5",
        "editor.selectionBackground": "#4f46e520",
        "editorCursor.foreground": "#4f46e5",
      },
    });
  }, []);

  useEffect(() => {
    const monaco = monacoRef.current;
    if (!monaco) return;
    monaco.editor.setTheme(isDark ? "recursion-dark" : "recursion-light");
  }, [isDark]);

  useEffect(() => {
    const editor = editorRef.current;
    const monaco = monacoRef.current;
    if (!editor || !monaco) return;

    const decorations: any[] = [];

    if (highlightLine !== null && highlightLine > 0) {
      decorations.push({
        range: new monaco.Range(highlightLine, 1, highlightLine, 1),
        options: {
          isWholeLine: true,
          className: "bg-indigo-500/20",
          glyphMarginClassName: "!bg-indigo-500 !rounded-full !w-2.5 !h-2.5 !mt-1.5 !ml-1",
        },
      });
    }

    if (sliceLines) {
      const totalLines = editor.getModel()?.getLineCount() ?? 0;
      for (let i = 1; i <= totalLines; i++) {
        if (!sliceLines.has(i)) {
          decorations.push({
            range: new monaco.Range(i, 1, i, 1),
            options: {
              isWholeLine: true,
              inlineClassName: "opacity-25",
            },
          });
        } else {
          decorations.push({
            range: new monaco.Range(i, 1, i, 1),
            options: {
              isWholeLine: true,
              className: "bg-amber-500/10 border-l-2 border-amber-500",
            },
          });
        }
      }
    }

    decorationsRef.current = editor.deltaDecorations(
      decorationsRef.current,
      decorations,
    );
  }, [highlightLine, sliceLines]);

  return (
    <div className="flex h-full flex-col">
      <div
        className="flex items-center justify-between border-b px-4 py-2"
        style={{
          borderColor: "var(--rv-border)",
          background: "var(--rv-surface-card)",
        }}
      >
        <span
          className="text-xs font-medium uppercase tracking-widest"
          style={{ color: "var(--rv-text-faint)" }}
        >
          Editor
        </span>
        <span
          className="rounded px-2 py-0.5 text-[11px]"
          style={{
            background: "var(--rv-bg-tertiary)",
            color: "var(--rv-text-muted)",
          }}
        >
          {LANG_MAP[language]}
        </span>
      </div>
      <div className="flex-1">
        <Editor
          height="100%"
          language={LANG_MAP[language]}
          value={code}
          onChange={(val) => onChange(val ?? "")}
          onMount={handleMount}
          theme={isDark ? "recursion-dark" : "recursion-light"}
          options={{
            fontSize: 13,
            fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
            fontLigatures: true,
            minimap: { enabled: false },
            lineNumbers: "on",
            glyphMargin: true,
            folding: true,
            scrollBeyondLastLine: false,
            padding: { top: 12 },
            renderLineHighlight: "all",
            cursorBlinking: "smooth",
            smoothScrolling: true,
            tabSize: 4,
            automaticLayout: true,
          }}
        />
      </div>
    </div>
  );
}
