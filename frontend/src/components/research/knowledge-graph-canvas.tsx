"use client";

import React, { useMemo, useState } from "react";
import { ZoomIn, ZoomOut, RotateCcw } from "lucide-react";
import type { GraphEdge, GraphNode } from "@/types/api";
import { Button } from "@/components/ui/button";

interface Props {
  nodes: GraphNode[];
  edges: GraphEdge[];
  selectedNodeId: string | null;
  onSelectNode: (node: GraphNode) => void;
}

const NODE_COLORS: Record<GraphNode["node_type"], string> = {
  paper: "#4338ca",
  author: "#0f766e",
  topic: "#b45309",
  institution: "#6d28d9",
};

interface PositionedNode extends GraphNode {
  x: number;
  y: number;
}

export function KnowledgeGraphCanvas({ nodes, edges, selectedNodeId, onSelectNode }: Props) {
  const [zoom, setZoom] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [dragging, setDragging] = useState<{ startX: number; startY: number } | null>(null);

  const layout = useMemo(() => {
    const width = 880;
    const height = 540;
    const cx = width / 2;
    const cy = height / 2;

    // Deterministic force-directed spring layout
    const positions = new Map<string, { x: number; y: number; vx: number; vy: number }>();
    nodes.forEach((n, idx) => {
      const angle = (2 * Math.PI * idx) / Math.max(nodes.length, 1);
      const radius = n.node_type === "paper" ? 130 : n.node_type === "topic" ? 210 : 250;
      positions.set(n.id, {
        x: cx + Math.cos(angle) * radius,
        y: cy + Math.sin(angle) * radius,
        vx: 0,
        vy: 0,
      });
    });

    for (let iter = 0; iter < 90; iter++) {
      // Repulsion
      for (let i = 0; i < nodes.length; i++) {
        const a = positions.get(nodes[i].id)!;
        for (let j = i + 1; j < nodes.length; j++) {
          const b = positions.get(nodes[j].id)!;
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const dist2 = dx * dx + dy * dy + 1;
          const force = 1600 / dist2;
          const dist = Math.sqrt(dist2);
          const fx = (dx / dist) * force;
          const fy = (dy / dist) * force;
          a.vx += fx;
          a.vy += fy;
          b.vx -= fx;
          b.vy -= fy;
        }
      }
      // Edge attraction
      for (const e of edges) {
        const s = positions.get(e.source);
        const t = positions.get(e.target);
        if (!s || !t) continue;
        const dx = t.x - s.x;
        const dy = t.y - s.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const targetLen = 95;
        const pull = (dist - targetLen) * 0.04;
        const fx = (dx / dist) * pull;
        const fy = (dy / dist) * pull;
        s.vx += fx;
        s.vy += fy;
        t.vx -= fx;
        t.vy -= fy;
      }
      // Center gravity & integration
      for (const n of nodes) {
        const p = positions.get(n.id)!;
        p.vx = (p.vx + (cx - p.x) * 0.015) * 0.72;
        p.vy = (p.vy + (cy - p.y) * 0.015) * 0.72;
        p.x = Math.max(40, Math.min(width - 40, p.x + p.vx));
        p.y = Math.max(40, Math.min(height - 40, p.y + p.vy));
      }
    }

    const positioned: PositionedNode[] = nodes.map((n) => {
      const p = positions.get(n.id)!;
      return { ...n, x: p.x, y: p.y };
    });
    const map = new Map(positioned.map((p) => [p.id, p]));
    return { positioned, map, width, height };
  }, [nodes, edges]);

  const connectedToSelected = useMemo(() => {
    if (!selectedNodeId) return new Set<string>();
    const set = new Set<string>([selectedNodeId]);
    edges.forEach((e) => {
      if (e.source === selectedNodeId) set.add(e.target);
      if (e.target === selectedNodeId) set.add(e.source);
    });
    return set;
  }, [edges, selectedNodeId]);

  return (
    <div className="relative overflow-hidden rounded-xl border bg-card">
      <div className="absolute right-3 top-3 z-10 flex gap-1.5 rounded-lg border bg-background/90 p-1 shadow-sm">
        <Button size="icon" variant="ghost" onClick={() => setZoom((z) => Math.min(2.4, z + 0.2))} aria-label="Zoom in">
          <ZoomIn className="h-4 w-4" />
        </Button>
        <Button size="icon" variant="ghost" onClick={() => setZoom((z) => Math.max(0.5, z - 0.2))} aria-label="Zoom out">
          <ZoomOut className="h-4 w-4" />
        </Button>
        <Button
          size="icon"
          variant="ghost"
          onClick={() => {
            setZoom(1);
            setPan({ x: 0, y: 0 });
          }}
          aria-label="Reset view"
        >
          <RotateCcw className="h-4 w-4" />
        </Button>
      </div>

      <svg
        viewBox={`0 0 ${layout.width} ${layout.height}`}
        className="h-[520px] w-full cursor-grab active:cursor-grabbing"
        onMouseDown={(e) => setDragging({ startX: e.clientX - pan.x, startY: e.clientY - pan.y })}
        onMouseMove={(e) => {
          if (dragging) {
            setPan({ x: e.clientX - dragging.startX, y: e.clientY - dragging.startY });
          }
        }}
        onMouseUp={() => setDragging(null)}
        onMouseLeave={() => setDragging(null)}
      >
        <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoom})`}>
          {edges.map((e, idx) => {
            const s = layout.map.get(e.source);
            const t = layout.map.get(e.target);
            if (!s || !t) return null;
            const highlighted =
              !selectedNodeId || (e.source === selectedNodeId || e.target === selectedNodeId);
            return (
              <line
                key={idx}
                x1={s.x}
                y1={s.y}
                x2={t.x}
                y2={t.y}
                stroke={e.relationship === "cites" ? "#4338ca" : "#94a3b8"}
                strokeWidth={e.relationship === "cites" ? 2 : 1.1}
                strokeDasharray={e.is_inferred ? "4 3" : undefined}
                opacity={highlighted ? 0.8 : 0.15}
              />
            );
          })}

          {layout.positioned.map((node) => {
            const isSelected = node.id === selectedNodeId;
            const isNeighbor = connectedToSelected.has(node.id);
            const opacity = !selectedNodeId || isNeighbor ? 1 : 0.25;
            const radius = node.node_type === "paper" ? 11 : 8;

            return (
              <g
                key={node.id}
                transform={`translate(${node.x}, ${node.y})`}
                className="cursor-pointer"
                opacity={opacity}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectNode(node);
                }}
              >
                <circle
                  r={isSelected ? radius + 3 : radius}
                  fill={NODE_COLORS[node.node_type]}
                  stroke={isSelected ? "#111827" : "#ffffff"}
                  strokeWidth={isSelected ? 2.5 : 1.5}
                />
                <text
                  y={radius + 12}
                  textAnchor="middle"
                  className="fill-foreground text-[9px] font-medium select-none"
                >
                  {node.label.slice(0, 26)}
                  {node.label.length > 26 ? "..." : ""}
                </text>
              </g>
            );
          })}
        </g>
      </svg>

      <div className="flex flex-wrap items-center gap-4 border-t bg-muted/30 px-4 py-2.5 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-[#4338ca]" /> Paper
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-[#0f766e]" /> Author
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-[#b45309]" /> Topic
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-[#6d28d9]" /> Institution
        </span>
        <span className="ml-auto">Solid line: Direct metadata/citation · Dashed line: Inferred shared topics</span>
      </div>
    </div>
  );
}

