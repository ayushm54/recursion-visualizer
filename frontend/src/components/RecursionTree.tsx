import { useEffect, useRef, useState, useCallback } from "react";
import * as d3 from "d3";
import { motion, AnimatePresence } from "framer-motion";
import type { TreeNode } from "../types";
import {
  ZoomIn,
  ZoomOut,
  Maximize2,
  Layers,
} from "lucide-react";
import { useTheme } from "../hooks/useTheme";

interface RecursionTreeProps {
  tree: TreeNode | null;
  activeCallId: number | null;
  sliceCallIds: Set<number> | null;
  onNodeClick: (callId: number) => void;
  onNodeRightClick: (callId: number) => void;
}

interface D3Node {
  call_id: number;
  label: string;
  return_value: string | null;
  depth: number;
  status: "waiting" | "active" | "completed";
  children: D3Node[];
  args: Record<string, string>;
  function: string;
}

function treeToD3(node: TreeNode): D3Node {
  return {
    call_id: node.call_id,
    label: node.label,
    return_value: node.return_value,
    depth: node.depth,
    status: node.status,
    args: node.args,
    function: node.function,
    children: node.children.map(treeToD3),
  };
}

const DARK_STATUS = {
  waiting: { fill: "#27272a", stroke: "#52525b", text: "#a1a1aa" },
  active: { fill: "#312e81", stroke: "#818cf8", text: "#e0e7ff" },
  completed: { fill: "#064e3b", stroke: "#34d399", text: "#d1fae5" },
};

const LIGHT_STATUS = {
  waiting: { fill: "#f4f4f5", stroke: "#d4d4d8", text: "#71717a" },
  active: { fill: "#e0e7ff", stroke: "#6366f1", text: "#312e81" },
  completed: { fill: "#d1fae5", stroke: "#10b981", text: "#064e3b" },
};

const DARK_SLICE = {
  active: { fill: "#451a03", stroke: "#f59e0b", text: "#fef3c7" },
  faded: { fill: "#18181b", stroke: "#3f3f46", text: "#52525b" },
};

const LIGHT_SLICE = {
  active: { fill: "#fef3c7", stroke: "#d97706", text: "#78350f" },
  faded: { fill: "#fafafa", stroke: "#e4e4e7", text: "#d4d4d8" },
};

export function RecursionTree({
  tree,
  activeCallId,
  sliceCallIds,
  onNodeClick,
  onNodeRightClick,
}: RecursionTreeProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const zoomRef = useRef<d3.ZoomBehavior<SVGSVGElement, unknown>>(null);
  const [tooltip, setTooltip] = useState<{
    x: number;
    y: number;
    node: D3Node;
  } | null>(null);
  const { isDark } = useTheme();

  const resetZoom = useCallback(() => {
    const svg = svgRef.current;
    if (!svg || !zoomRef.current) return;
    d3.select(svg)
      .transition()
      .duration(500)
      .call(zoomRef.current.transform, d3.zoomIdentity);
  }, []);

  const zoomIn = useCallback(() => {
    const svg = svgRef.current;
    if (!svg || !zoomRef.current) return;
    d3.select(svg).transition().duration(300).call(zoomRef.current.scaleBy, 1.3);
  }, []);

  const zoomOut = useCallback(() => {
    const svg = svgRef.current;
    if (!svg || !zoomRef.current) return;
    d3.select(svg).transition().duration(300).call(zoomRef.current.scaleBy, 0.7);
  }, []);

  useEffect(() => {
    const svg = svgRef.current;
    const container = containerRef.current;
    if (!svg || !container) return;

    const STATUS = isDark ? DARK_STATUS : LIGHT_STATUS;
    const SLICE = isDark ? DARK_SLICE : LIGHT_SLICE;
    const linkColor = isDark ? "#4f46e5" : "#6366f1";
    const linkFaded = isDark ? "#27272a" : "#e4e4e7";
    const emptyTextColor = isDark ? "#52525b" : "#a1a1aa";
    const returnCompletedColor = isDark ? "#6ee7b7" : "#059669";
    const returnOtherColor = isDark ? "#71717a" : "#a1a1aa";
    const depthFill = isDark ? "#312e81" : "#e0e7ff";
    const depthStroke = isDark ? "#4f46e5" : "#6366f1";
    const depthText = isDark ? "#c7d2fe" : "#312e81";
    const activeStroke = "#f472b6";

    const width = container.clientWidth;
    const height = container.clientHeight;

    const svgSel = d3.select(svg).attr("width", width).attr("height", height);
    svgSel.selectAll("*").remove();

    if (!tree) {
      svgSel
        .append("text")
        .attr("x", width / 2)
        .attr("y", height / 2)
        .attr("text-anchor", "middle")
        .attr("fill", emptyTextColor)
        .attr("font-size", "14px")
        .text("Run code to visualize the recursion tree");
      return;
    }

    const data = treeToD3(tree);
    const root = d3.hierarchy(data);
    const nodeCount = root.descendants().length;
    const treeWidth = Math.max(width - 80, nodeCount * 60);
    const treeHeight = Math.max(height - 80, (root.height + 1) * 120);

    const treeLayout = d3.tree<D3Node>().size([treeWidth, treeHeight]);
    treeLayout(root as d3.HierarchyNode<D3Node>);

    const g = svgSel.append("g");

    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.1, 4])
      .on("zoom", (event) => {
        g.attr("transform", event.transform);
      });

    svgSel.call(zoom);
    zoomRef.current = zoom;

    const offsetX = (width - treeWidth) / 2;
    const offsetY = 40;
    svgSel.call(
      zoom.transform,
      d3.zoomIdentity.translate(offsetX, offsetY).scale(
        Math.min(1, width / (treeWidth + 80), height / (treeHeight + 80)),
      ),
    );

    g.selectAll(".link")
      .data(root.links())
      .enter()
      .append("path")
      .attr("class", "link")
      .attr("d", (d: any) => {
        return `M${d.source.x},${d.source.y + 24}
                C${d.source.x},${(d.source.y + d.target.y) / 2}
                 ${d.target.x},${(d.source.y + d.target.y) / 2}
                 ${d.target.x},${d.target.y - 24}`;
      })
      .attr("fill", "none")
      .attr("stroke", (d: any) => {
        const child = d.target.data as D3Node;
        if (sliceCallIds && !sliceCallIds.has(child.call_id)) return linkFaded;
        return linkColor;
      })
      .attr("stroke-width", 2)
      .attr("stroke-opacity", (d: any) => {
        const child = d.target.data as D3Node;
        if (sliceCallIds && !sliceCallIds.has(child.call_id)) return 0.3;
        return 0.6;
      });

    const nodes = g
      .selectAll(".node")
      .data(root.descendants())
      .enter()
      .append("g")
      .attr("class", "node")
      .attr("transform", (d: any) => `translate(${d.x},${d.y})`)
      .style("cursor", "pointer");

    nodes
      .append("rect")
      .attr("x", -60)
      .attr("y", -22)
      .attr("width", 120)
      .attr("height", 44)
      .attr("rx", 10)
      .attr("ry", 10)
      .attr("fill", (d: any) => {
        const n = d.data as D3Node;
        if (sliceCallIds) {
          return sliceCallIds.has(n.call_id) ? SLICE.active.fill : SLICE.faded.fill;
        }
        return STATUS[n.status].fill;
      })
      .attr("stroke", (d: any) => {
        const n = d.data as D3Node;
        if (n.call_id === activeCallId) return activeStroke;
        if (sliceCallIds) {
          return sliceCallIds.has(n.call_id) ? SLICE.active.stroke : SLICE.faded.stroke;
        }
        return STATUS[n.status].stroke;
      })
      .attr("stroke-width", (d: any) =>
        d.data.call_id === activeCallId ? 2.5 : 1.5,
      );

    nodes
      .append("text")
      .attr("text-anchor", "middle")
      .attr("y", -4)
      .attr("font-size", "11px")
      .attr("font-weight", "600")
      .attr("font-family", "'JetBrains Mono', monospace")
      .attr("fill", (d: any) => {
        const n = d.data as D3Node;
        if (sliceCallIds) {
          return sliceCallIds.has(n.call_id) ? SLICE.active.text : SLICE.faded.text;
        }
        return STATUS[n.status].text;
      })
      .text((d: any) => {
        const label = d.data.label as string;
        return label.length > 16 ? label.slice(0, 15) + "…" : label;
      });

    nodes
      .filter((d: any) => d.data.return_value != null)
      .append("text")
      .attr("text-anchor", "middle")
      .attr("y", 13)
      .attr("font-size", "10px")
      .attr("font-family", "'JetBrains Mono', monospace")
      .attr("fill", (d: any) => {
        const n = d.data as D3Node;
        return n.status === "completed" ? returnCompletedColor : returnOtherColor;
      })
      .text((d: any) => `→ ${d.data.return_value}`);

    nodes
      .append("circle")
      .attr("cx", 54)
      .attr("cy", -16)
      .attr("r", 8)
      .attr("fill", depthFill)
      .attr("stroke", depthStroke)
      .attr("stroke-width", 1);

    nodes
      .append("text")
      .attr("x", 54)
      .attr("y", -12)
      .attr("text-anchor", "middle")
      .attr("font-size", "8px")
      .attr("font-weight", "700")
      .attr("fill", depthText)
      .text((d: any) => d.data.depth);

    nodes.on("click", (_event: any, d: any) => {
      onNodeClick(d.data.call_id);
    });

    nodes.on("contextmenu", (event: any, d: any) => {
      event.preventDefault();
      onNodeRightClick(d.data.call_id);
    });

    nodes.on("mouseenter", (event: any, d: any) => {
      const [x, y] = d3.pointer(event, container);
      setTooltip({ x, y: y - 10, node: d.data });
    });

    nodes.on("mouseleave", () => {
      setTooltip(null);
    });
  }, [tree, activeCallId, sliceCallIds, onNodeClick, onNodeRightClick, isDark]);

  return (
    <div
      ref={containerRef}
      className="relative h-full w-full overflow-hidden"
      style={{ background: "var(--rv-bg-primary)" }}
    >
      <div className="absolute left-3 top-3 z-10 flex items-center gap-2">
        <span
          className="text-xs font-medium uppercase tracking-widest"
          style={{ color: "var(--rv-text-faint)" }}
        >
          Recursion Tree
        </span>
      </div>

      <div className="absolute right-3 top-3 z-10 flex gap-1">
        {[
          { action: zoomIn, icon: <ZoomIn className="h-3.5 w-3.5" /> },
          { action: zoomOut, icon: <ZoomOut className="h-3.5 w-3.5" /> },
          { action: resetZoom, icon: <Maximize2 className="h-3.5 w-3.5" /> },
        ].map((btn, i) => (
          <button
            key={i}
            onClick={btn.action}
            className="rounded-md border p-1.5 backdrop-blur transition hover:opacity-80"
            style={{
              borderColor: "var(--rv-border-subtle)",
              background: "var(--rv-bg-secondary)",
              color: "var(--rv-text-muted)",
            }}
          >
            {btn.icon}
          </button>
        ))}
      </div>

      <div className="absolute bottom-3 left-3 z-10 flex gap-3">
        {[
          { color: isDark ? "#52525b" : "#d4d4d8", label: "Waiting" },
          { color: "#818cf8", label: "Active" },
          { color: "#34d399", label: "Completed" },
        ].map((item) => (
          <div key={item.label} className="flex items-center gap-1.5">
            <div
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: item.color }}
            />
            <span className="text-[10px]" style={{ color: "var(--rv-text-faint)" }}>
              {item.label}
            </span>
          </div>
        ))}
      </div>

      {sliceCallIds && (
        <div className="absolute bottom-3 right-3 z-10 flex items-center gap-2 rounded-md border border-amber-500/30 bg-amber-950/80 px-3 py-1.5 text-xs text-amber-300 backdrop-blur">
          <Layers className="h-3.5 w-3.5" />
          Slice active — right-click a node to recompute
        </div>
      )}

      <svg ref={svgRef} className="h-full w-full" />

      <AnimatePresence>
        {tooltip && (
          <motion.div
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="pointer-events-none absolute z-50 rounded-lg border px-3 py-2 text-xs shadow-xl"
            style={{
              left: tooltip.x + 12,
              top: tooltip.y,
              borderColor: "var(--rv-border-subtle)",
              background: "var(--rv-bg-secondary)",
            }}
          >
            <div className="font-semibold" style={{ color: "var(--rv-text-primary)" }}>
              {tooltip.node.label}
            </div>
            {Object.entries(tooltip.node.args).length > 0 && (
              <div className="mt-1 space-y-0.5">
                {Object.entries(tooltip.node.args).map(([k, v]) => (
                  <div key={k} style={{ color: "var(--rv-text-muted)" }}>
                    <span className="text-indigo-400">{k}</span> = {v}
                  </div>
                ))}
              </div>
            )}
            {tooltip.node.return_value != null && (
              <div className="mt-1 text-emerald-400">
                return {tooltip.node.return_value}
              </div>
            )}
            <div className="mt-1" style={{ color: "var(--rv-text-faint)" }}>
              Depth: {tooltip.node.depth} | Status: {tooltip.node.status}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
