"use client";

import type { CytoscapeElements } from "@/lib/types";
import cytoscape, { type Core } from "cytoscape";
import { useEffect, useRef, useState } from "react";

export function AttackGraphCanvas({ elements }: { elements: CytoscapeElements }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const cyRef = useRef<Core | null>(null);
  const [selected, setSelected] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      elements: [...elements.nodes, ...elements.edges],
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            "font-size": 9,
            color: "#aab4c2",
            "text-valign": "bottom",
            "text-margin-y": 6,
            "background-color": "#1f2733",
            "border-width": 2,
            "border-color": "#2a3542",
            width: 34,
            height: 34,
          },
        },
        {
          selector: "node[?owned]",
          style: { "background-color": "#58a6ff", "border-color": "#79b8ff", width: 42, height: 42 },
        },
        {
          selector: "node[?highlyPrivileged]",
          style: { "background-color": "#f85149", "border-color": "#ff7b72", shape: "diamond", width: 44, height: 44 },
        },
        {
          selector: "node[?onAttackPath][!owned][!highlyPrivileged]",
          style: { "border-color": "#d29922", "border-width": 3 },
        },
        {
          selector: "edge",
          style: {
            width: 1.5,
            "line-color": "#2a3542",
            "target-arrow-color": "#2a3542",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
            label: "data(label)",
            "font-size": 7,
            color: "#6b7889",
            "text-rotation": "autorotate",
            "text-margin-y": -6,
          },
        },
        {
          selector: "edge[?onAttackPath]",
          style: { "line-color": "#d29922", "target-arrow-color": "#d29922", width: 2.5 },
        },
      ],
      layout: { name: "breadthfirst", directed: true, spacingFactor: 1.4, padding: 30 },
      wheelSensitivity: 0.2,
    });

    cy.on("tap", "node, edge", (evt) => setSelected(evt.target.data()));
    cy.on("tap", (evt) => {
      if (evt.target === cy) setSelected(null);
    });

    cyRef.current = cy;
    return () => cy.destroy();
  }, [elements]);

  return (
    <div className="relative">
      <div ref={containerRef} className="h-[560px] w-full rounded-lg border border-border bg-[#0d1218]" />
      {selected && (
        <div className="absolute bottom-4 right-4 w-72 rounded-lg border border-border bg-surface-raised p-4 text-xs shadow-xl">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-muted">
            {selected.source ? "Edge" : "Node"} details
          </div>
          <pre className="whitespace-pre-wrap break-words font-mono text-[11px] text-foreground/90">
            {JSON.stringify(selected, null, 2)}
          </pre>
        </div>
      )}
      <div className="absolute left-4 top-4 flex flex-col gap-1.5 rounded-lg border border-border bg-surface-raised/90 p-3 text-[11px] backdrop-blur">
        <Legend color="#58a6ff" label="Foothold (owned)" />
        <Legend color="#f85149" label="High-value target" shape="diamond" />
        <Legend color="#d29922" label="On a ranked attack path" outline />
      </div>
    </div>
  );
}

function Legend({ color, label, shape, outline }: { color: string; label: string; shape?: "diamond"; outline?: boolean }) {
  return (
    <div className="flex items-center gap-2">
      <span
        className="inline-block h-2.5 w-2.5 shrink-0"
        style={{
          backgroundColor: outline ? "transparent" : color,
          border: outline ? `2px solid ${color}` : undefined,
          borderRadius: shape === "diamond" ? 2 : 999,
          transform: shape === "diamond" ? "rotate(45deg)" : undefined,
        }}
      />
      <span className="text-muted">{label}</span>
    </div>
  );
}
