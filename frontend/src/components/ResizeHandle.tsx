import { useState } from "react";

interface ResizeHandleProps {
  onMouseDown: (e: React.MouseEvent) => void;
}

export function ResizeHandle({ onMouseDown }: ResizeHandleProps) {
  const [hovered, setHovered] = useState(false);

  return (
    <div
      onMouseDown={onMouseDown}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      className="relative z-20 flex w-[5px] shrink-0 cursor-col-resize items-center justify-center"
      style={{ background: hovered ? "var(--rv-border-subtle)" : "transparent" }}
    >
      <div
        className="h-8 w-[3px] rounded-full transition-all duration-150"
        style={{
          background: hovered ? "var(--rv-text-faint)" : "var(--rv-border)",
          opacity: hovered ? 1 : 0.5,
          transform: hovered ? "scaleY(1.3)" : "scaleY(1)",
        }}
      />
    </div>
  );
}
