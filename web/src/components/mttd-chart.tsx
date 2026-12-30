"use client";

import type { Detection } from "@/lib/types";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export function MttdChart({ detections }: { detections: Detection[] }) {
  const data = detections
    .filter((d) => d.mttd_seconds !== null)
    .map((d) => ({ name: d.technique_id, mttd: d.mttd_seconds, step: d.step_id }))
    .sort((a, b) => (a.mttd ?? 0) - (b.mttd ?? 0));

  if (data.length === 0) {
    return <div className="flex h-56 items-center justify-center text-xs text-muted">No detections with a measured MTTD.</div>;
  }

  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#212b38" vertical={false} />
        <XAxis dataKey="name" tick={{ fill: "#7d8aa0", fontSize: 10 }} axisLine={{ stroke: "#212b38" }} tickLine={false} />
        <YAxis
          tick={{ fill: "#7d8aa0", fontSize: 10 }}
          axisLine={{ stroke: "#212b38" }}
          tickLine={false}
          label={{ value: "MTTD (s)", angle: -90, position: "insideLeft", fill: "#7d8aa0", fontSize: 10 }}
        />
        <Tooltip
          contentStyle={{ background: "#141b27", border: "1px solid #212b38", borderRadius: 8, fontSize: 12 }}
          labelStyle={{ color: "#e6edf3" }}
        />
        <Bar dataKey="mttd" fill="#58a6ff" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
